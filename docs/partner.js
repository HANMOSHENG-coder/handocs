'use strict';
(() => {
 const devices = document.querySelectorAll('[data-os]')
 const panels = document.querySelectorAll('[data-panel], [data-steps]')
 function selectDevice(os) {
  for (const button of devices) {
   button.setAttribute('aria-pressed', String(button.dataset.os === os))
  }
  for (const panel of panels) {
   panel.hidden = (panel.dataset.panel || panel.dataset.steps) !== os
  }
 }
 for (const button of devices) {
  button.addEventListener('click', () => selectDevice(button.dataset.os))
 }
})()
