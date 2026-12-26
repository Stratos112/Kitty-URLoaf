#!/usr/bin/env python3
"""
Upload local assets/pants → Google Drive folder, overwriting existing files.

Usage:
  python3 .claude/push-drive.py            # upload everything
  python3 .claude/push-drive.py Anim/      # upload one subfolder only
  python3 .claude/push-drive.py --dry-run  # list what would be uploaded
"""

import os
import sys
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

DRIVE_FOLDER_ID = "1u2YtwXf8GQbAJG5zpPu5rbDUNuXnOm7n"
LOCAL_PATH      = "assets/pants"

SCOPES     = ["https://www.googleapis.com/auth/drive.file",
              "https://www.googleapis.com/auth/drive"]
HERE       = Path(__file__).resolve().parent
ROOT       = HERE.parent
CREDS_FILE = HERE / "credentials.json"
TOKEN_FILE = HERE / "token-push.json"   # separate token so pull stays read-only
LOCAL_ROOT = ROOT / LOCAL_PATH


def auth():
    creds = None
    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDS_FILE.exists():
                sys.exit(f"Missing {CREDS_FILE}")
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDS_FILE), SCOPES)
            creds = flow.run_local_server(port=0)
        TOKEN_FILE.write_text(creds.to_json())
    return creds


def list_folder(service, folder_id):
    items, page_token = [], None
    while True:
        resp = service.files().list(
            q=f"'{folder_id}' in parents and trashed = false",
            fields="nextPageToken, files(id, name, mimeType)",
            pageToken=page_token,
            pageSize=1000,
        ).execute()
        items.extend(resp.get("files", []))
        page_token = resp.get("nextPageToken")
        if not page_token:
            break
    return items


def get_or_create_folder(service, name, parent_id):
    results = service.files().list(
        q=f"'{parent_id}' in parents and name='{name}' and mimeType='application/vnd.google-apps.folder' and trashed=false",
        fields="files(id, name)",
    ).execute().get("files", [])
    if results:
        return results[0]["id"]
    meta = {"name": name, "mimeType": "application/vnd.google-apps.folder", "parents": [parent_id]}
    return service.files().create(body=meta, fields="id").execute()["id"]


def upload_file(service, local_path: Path, drive_folder_id: str, existing: dict, dry_run: bool):
    name = local_path.name
    mime = "image/png" if local_path.suffix == ".png" else "image/apng"
    label = str(local_path.relative_to(LOCAL_ROOT))

    if dry_run:
        action = "upd" if name in existing else "new"
        print(f"  {action}  {label}")
        return

    media = MediaFileUpload(str(local_path), mimetype=mime, resumable=False)
    if name in existing:
        service.files().update(fileId=existing[name], media_body=media).execute()
        print(f"  upd  {label}")
    else:
        meta = {"name": name, "parents": [drive_folder_id]}
        service.files().create(body=meta, media_body=media, fields="id").execute()
        print(f"  new  {label}")


def push_folder(service, local_dir: Path, drive_folder_id: str, filter_prefix: str, dry_run: bool):
    drive_items = list_folder(service, drive_folder_id)
    existing_files   = {i["name"]: i["id"] for i in drive_items if i["mimeType"] != "application/vnd.google-apps.folder"}
    existing_folders = {i["name"]: i["id"] for i in drive_items if i["mimeType"] == "application/vnd.google-apps.folder"}

    for item in sorted(local_dir.iterdir()):
        rel = str(item.relative_to(LOCAL_ROOT))
        if filter_prefix and not rel.startswith(filter_prefix.rstrip("/")):
            continue
        if item.is_dir():
            child_id = existing_folders.get(item.name)
            if not child_id:
                if dry_run:
                    print(f"  new  {rel}/")
                    child_id = "__dry__"
                else:
                    child_id = get_or_create_folder(service, item.name, drive_folder_id)
            push_folder(service, item, child_id, "", dry_run)
        elif item.suffix in (".png", ".apng"):
            upload_file(service, item, drive_folder_id, existing_files, dry_run)


def main():
    args     = sys.argv[1:]
    dry_run  = "--dry-run" in args
    args     = [a for a in args if not a.startswith("--")]
    filter_  = args[0] if args else ""

    print("Authenticating...")
    service = build("drive", "v3", credentials=auth())

    print(f"{'[dry run] ' if dry_run else ''}Pushing {LOCAL_PATH}/ → Drive:{DRIVE_FOLDER_ID}")
    if filter_:
        print(f"  filter: {filter_}")
    push_folder(service, LOCAL_ROOT, DRIVE_FOLDER_ID, filter_, dry_run)
    print("\ndone.")


if __name__ == "__main__":
    main()
