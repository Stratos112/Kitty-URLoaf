(function () {
'use strict';

var POS_TOP  = PANTS_TOP_PX;
var POS_LEFT = PANTS_LEFT_PX;
var LOC      = 'PANTS_LOC';
var SIZE     = 300;
var M        = PANTS_MANIFEST;

/*PANTS_ENGINE*/

if (document.getElementById('pants')) return;

var host = document.createElement('div');
host.id = 'pants';
host.style.cssText =
  'position:fixed;overflow:visible;z-index:9999;pointer-events:none;' +
  'top:' + POS_TOP + 'px;left:' + POS_LEFT + 'px;width:' + SIZE + 'px;height:' + SIZE + 'px';
document.documentElement.dataset.pantsLoc = LOC;
document.documentElement.appendChild(host);

Pants(host, M, function (u) { return u; }).enter();

}());
