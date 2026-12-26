const BASE = '../../assets/pants/';
const stage = document.getElementById('stage');
const debugBtn = document.getElementById('debugBtn');
let cat;

async function start() {
  const M = await fetch(BASE + 'manifest.json').then(r => r.json());
  stage.hidden = false;
  debugBtn.hidden = false;
  run(M);
}

function run(M) {
  if (cat) cat.stop();
  const host = document.getElementById('pants');
  host.innerHTML = '';
  cat = Pants(host, M, p => BASE + p);
  cat.enter();
}

debugBtn.addEventListener('click', start);

chrome.storage.local.get({ edition: 'simple' }, ({ edition }) => {
  if (edition !== 'deluxe') {
    document.getElementById('simple-notice').hidden = false;
    return;
  }
  start();
});
