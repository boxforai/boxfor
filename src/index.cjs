"use strict";

let _esmPromise = null;
function loadEsm() {
  if (!_esmPromise) {
    _esmPromise = import("./index.mjs");
  }
  return _esmPromise;
}

async function expose(...args) {
  const mod = await loadEsm();
  return mod.expose(...args);
}

async function deploy(...args) {
  const mod = await loadEsm();
  return mod.deploy(...args);
}

async function ship(...args) {
  const mod = await loadEsm();
  return mod.ship(...args);
}

module.exports = {
  expose,
  deploy,
  ship,
  loadEsm,
};
