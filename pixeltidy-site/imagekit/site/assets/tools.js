/* Image tools: compress, resize, convert. Runs entirely in the browser (Canvas API). No uploads. */
(function () {
  'use strict';

  var root = document.getElementById('tool');
  var kind = document.body.getAttribute('data-tool');
  var preset = document.body.getAttribute('data-target') || '';
  if (!root || !kind) return;

  var MAX_FILES = 50;
  var MAX_BYTES = 50 * 1024 * 1024;
  var MAX_DIM = 8000;
  var EXT = { 'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp' };
  var LABEL = { 'image/jpeg': 'JPG', 'image/png': 'PNG', 'image/webp': 'WebP' };
  var BY_EXT = { jpg: 'image/jpeg', jpeg: 'image/jpeg', png: 'image/png', webp: 'image/webp', gif: 'image/gif', bmp: 'image/bmp', avif: 'image/avif' };
  var ALLOWED = /^image\/(jpeg|png|webp|gif|bmp|avif)$/;

  // ---------- helpers ----------
  function fmtBytes(n) {
    if (n < 1024) return n + ' B';
    if (n < 1048576) return (n / 1024).toFixed(1) + ' KB';
    return (n / 1048576).toFixed(2) + ' MB';
  }
  function extOf(name) {
    var m = /\.([a-z0-9]+)$/i.exec(name);
    return m ? m[1].toLowerCase() : '';
  }
  function baseName(name) {
    return name.replace(/\.[^.]+$/, '') || 'image';
  }
  function typeOf(file) {
    return file.type || BY_EXT[extOf(file.name)] || '';
  }
  function sleep(ms) {
    return new Promise(function (r) { setTimeout(r, ms); });
  }

  // ZIP-START
  var crcTable = (function () {
    var t = new Uint32Array(256);
    for (var n = 0; n < 256; n++) {
      var c = n;
      for (var k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1;
      t[n] = c >>> 0;
    }
    return t;
  })();
  function crc32(buf) {
    var c = 0xFFFFFFFF;
    for (var i = 0; i < buf.length; i++) c = crcTable[(c ^ buf[i]) & 255] ^ (c >>> 8);
    return (c ^ 0xFFFFFFFF) >>> 0;
  }
  // Minimal "store" ZIP writer (no compression; images are already compressed).
  async function makeZip(files) {
    var enc = new TextEncoder();
    var chunks = [], central = [], offset = 0, cdSize = 0;
    for (var i = 0; i < files.length; i++) {
      var data = new Uint8Array(await files[i].blob.arrayBuffer());
      var name = enc.encode(files[i].name);
      var crc = crc32(data);
      var lh = new DataView(new ArrayBuffer(30));
      lh.setUint32(0, 0x04034b50, true);
      lh.setUint16(4, 20, true);
      lh.setUint16(6, 0x0800, true);
      lh.setUint16(8, 0, true);
      lh.setUint16(10, 0, true);
      lh.setUint16(12, 0x21, true);
      lh.setUint32(14, crc, true);
      lh.setUint32(18, data.length, true);
      lh.setUint32(22, data.length, true);
      lh.setUint16(26, name.length, true);
      lh.setUint16(28, 0, true);
      chunks.push(lh.buffer, name, data);
      var ch = new DataView(new ArrayBuffer(46));
      ch.setUint32(0, 0x02014b50, true);
      ch.setUint16(4, 20, true);
      ch.setUint16(6, 20, true);
      ch.setUint16(8, 0x0800, true);
      ch.setUint16(10, 0, true);
      ch.setUint16(12, 0, true);
      ch.setUint16(14, 0x21, true);
      ch.setUint32(16, crc, true);
      ch.setUint32(20, data.length, true);
      ch.setUint32(24, data.length, true);
      ch.setUint16(28, name.length, true);
      ch.setUint32(42, offset, true);
      central.push(ch.buffer, name);
      cdSize += 46 + name.length;
      offset += 30 + name.length + data.length;
    }
    var end = new DataView(new ArrayBuffer(22));
    end.setUint32(0, 0x06054b50, true);
    end.setUint16(8, files.length, true);
    end.setUint16(10, files.length, true);
    end.setUint32(12, cdSize, true);
    end.setUint32(16, offset, true);
    return new Blob(chunks.concat(central, [end.buffer]), { type: 'application/zip' });
  }
  // ZIP-END

  function loadSource(file) {
    return (async function () {
      if (window.createImageBitmap) {
        try { return await createImageBitmap(file); } catch (e) { /* fall through */ }
      }
      return await new Promise(function (resolve, reject) {
        var u = URL.createObjectURL(file);
        var im = new Image();
        im.onload = function () { URL.revokeObjectURL(u); resolve(im); };
        im.onerror = function () { URL.revokeObjectURL(u); reject(new Error('Could not read this image')); };
        im.src = u;
      });
    })();
  }

  function encode(src, w, h, mime, q) {
    var c = document.createElement('canvas');
    c.width = w;
    c.height = h;
    var ctx = c.getContext('2d');
    if (!ctx) return Promise.reject(new Error('Canvas is not available in this browser'));
    if (mime === 'image/jpeg') {
      ctx.fillStyle = '#ffffff';
      ctx.fillRect(0, 0, w, h);
    }
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(src, 0, 0, w, h);
    return new Promise(function (resolve, reject) {
      c.toBlob(function (b) {
        if (!b) return reject(new Error('Could not export the image (it may be too large)'));
        if (b.type !== mime) return reject(new Error('This browser cannot export ' + (LABEL[mime] || mime) + '. Try Chrome, Edge or Firefox.'));
        resolve(b);
      }, mime, q);
    });
  }

  // ---------- UI ----------
  var optsHtml = '';
  if (kind === 'compress') {
    optsHtml =
      '<div class="opt"><label for="o-q">Quality: <b id="o-q-v">75</b>%</label><input id="o-q" type="range" min="10" max="100" value="75"></div>' +
      '<div class="opt"><label for="o-fmt">Output format</label><select id="o-fmt"><option value="keep">Same as original</option><option value="image/jpeg">JPG</option><option value="image/webp">WebP</option></select></div>' +
      '<div class="opt"><label for="o-mw">Max width in px (optional)</label><input id="o-mw" type="number" min="16" max="8000" placeholder="e.g. 1920"></div>';
  } else if (kind === 'resize') {
    optsHtml =
      '<div class="opt"><label for="o-mode">Resize by</label><select id="o-mode"><option value="px">Pixels</option><option value="pct">Percentage</option></select></div>' +
      '<div class="opt px"><label for="o-w">Width (px)</label><input id="o-w" type="number" min="1" max="8000" placeholder="auto"></div>' +
      '<div class="opt px"><label for="o-h">Height (px)</label><input id="o-h" type="number" min="1" max="8000" placeholder="auto"></div>' +
      '<div class="opt px"><span class="lbl">Aspect ratio</span><label class="chk"><input id="o-lock" type="checkbox" checked> Keep proportions</label></div>' +
      '<div class="opt pct" hidden><label for="o-p">Scale: <b id="o-p-v">50</b>%</label><input id="o-p" type="range" min="5" max="200" value="50"></div>';
  } else {
    if (preset) {
      optsHtml = '<div class="opt"><span class="lbl">Converting to</span><b>' + (LABEL[preset] || preset) + '</b></div>';
    } else {
      optsHtml = '<div class="opt"><label for="o-fmt">Convert to</label><select id="o-fmt"><option value="image/jpeg">JPG</option><option value="image/png">PNG</option><option value="image/webp">WebP</option></select></div>';
    }
    optsHtml += '<div class="opt" id="q-wrap"><label for="o-q">Quality: <b id="o-q-v">90</b>%</label><input id="o-q" type="range" min="10" max="100" value="90"></div>';
  }

  root.innerHTML =
    '<div class="dz" id="dz" tabindex="0" role="button" aria-label="Choose images or drop them here">' +
    '<input id="file" type="file" accept="image/jpeg,image/png,image/webp,image/gif,image/bmp,image/avif" multiple hidden>' +
    '<p class="dz-title">Drop images here or <u>choose files</u></p>' +
    '<p class="dz-sub">JPG, PNG, WebP, GIF, BMP, AVIF &middot; up to ' + MAX_FILES + ' files &middot; processed on your device, never uploaded</p></div>' +
    '<div class="opts" id="opts">' + optsHtml + '</div>' +
    '<div class="bar" id="bar" hidden><span class="sum" id="sum"></span><span><button class="btn" id="zip" type="button" hidden>Download all (ZIP)</button> <button class="btn ghost" id="clear" type="button">Clear</button></span></div>' +
    '<ul class="list" id="list"></ul>' +
    '<p class="err" id="err" role="alert" hidden></p>';

  var $ = function (id) { return document.getElementById(id); };
  var dz = $('dz'), fileInput = $('file'), optsEl = $('opts'), bar = $('bar'), sum = $('sum');
  var zipBtn = $('zip'), clearBtn = $('clear'), list = $('list'), errEl = $('err');

  var items = [], seq = 0, gen = 0, timer = null;

  function showErr(msg) {
    errEl.textContent = msg || '';
    errEl.hidden = !msg;
  }

  function readOpts() {
    var o = {};
    if (kind === 'compress') {
      o.q = +$('o-q').value;
      o.fmt = $('o-fmt').value;
      o.mw = parseInt($('o-mw').value, 10) || 0;
    } else if (kind === 'resize') {
      o.mode = $('o-mode').value;
      o.w = parseInt($('o-w').value, 10) || 0;
      o.h = parseInt($('o-h').value, 10) || 0;
      o.lock = $('o-lock').checked;
      o.p = +$('o-p').value;
    } else {
      o.fmt = preset || $('o-fmt').value;
      o.q = +$('o-q').value;
    }
    return o;
  }

  function validate(o) {
    if (kind === 'resize' && o.mode === 'px' && !o.w && !o.h) return 'Enter a width, a height, or both.';
    return '';
  }

  function syncOptsUi() {
    var qv = $('o-q-v');
    if (qv && $('o-q')) qv.textContent = $('o-q').value;
    if (kind === 'resize') {
      var pct = $('o-mode').value === 'pct';
      var px = optsEl.querySelectorAll('.px'), pc = optsEl.querySelectorAll('.pct'), i;
      for (i = 0; i < px.length; i++) px[i].hidden = pct;
      for (i = 0; i < pc.length; i++) pc[i].hidden = !pct;
      $('o-p-v').textContent = $('o-p').value;
    }
    if (kind === 'convert') {
      var f = preset || $('o-fmt').value;
      $('q-wrap').hidden = f === 'image/png';
    }
  }

  // ---------- processing ----------
  async function processOne(it, o) {
    if (!it.srcP) it.srcP = loadSource(it.file);
    var src = await it.srcP;
    var sw = src.naturalWidth || src.width, sh = src.naturalHeight || src.height;
    if (!sw || !sh) throw new Error('Could not read this image');
    var inMime = typeOf(it.file);
    var w = sw, h = sh, mime, q, name, kept = false, s;
    var base = baseName(it.file.name);

    if (kind === 'compress') {
      mime = o.fmt === 'keep' ? (EXT[inMime] ? inMime : 'image/png') : o.fmt;
      q = o.q / 100;
      if (o.mw && sw > o.mw) {
        w = o.mw;
        h = Math.max(1, Math.round(sh * o.mw / sw));
      }
    } else if (kind === 'resize') {
      if (o.mode === 'pct') {
        s = o.p / 100;
        w = Math.round(sw * s);
        h = Math.round(sh * s);
      } else if (o.w && o.h) {
        if (o.lock) {
          s = Math.min(o.w / sw, o.h / sh);
          w = Math.round(sw * s);
          h = Math.round(sh * s);
        } else {
          w = o.w;
          h = o.h;
        }
      } else if (o.w) {
        w = o.w;
        h = Math.round(sh * o.w / sw);
      } else {
        h = o.h;
        w = Math.round(sw * o.h / sh);
      }
      if (w > MAX_DIM || h > MAX_DIM) {
        s = MAX_DIM / Math.max(w, h);
        w = Math.round(w * s);
        h = Math.round(h * s);
      }
      w = Math.max(1, w);
      h = Math.max(1, h);
      mime = EXT[inMime] ? inMime : 'image/png';
      q = 0.92;
    } else {
      mime = o.fmt;
      q = o.q / 100;
    }

    var blob = await encode(src, w, h, mime, q);
    var ext = EXT[mime];

    if (kind === 'compress') {
      if (blob.size >= it.file.size && mime === inMime && w === sw) {
        blob = it.file;
        kept = true;
        name = it.file.name;
      } else {
        name = base + '-compressed.' + ext;
      }
    } else if (kind === 'resize') {
      name = base + '-' + w + 'x' + h + '.' + ext;
    } else {
      name = base + (ext === extOf(it.file.name) || (ext === 'jpg' && extOf(it.file.name) === 'jpeg') ? '-converted' : '') + '.' + ext;
    }
    return { blob: blob, name: name, w: w, h: h, sw: sw, sh: sh, kept: kept, mime: mime, inMime: inMime };
  }

  async function processAll() {
    var my = ++gen;
    var o = readOpts();
    var msg = validate(o);
    var sig = JSON.stringify(o);
    if (msg) {
      items.forEach(function (it) { it.status = 'pending'; it.note = msg; updateRow(it); });
      updateSummary();
      return;
    }
    showErr('');
    for (var i = 0; i < items.length; i++) {
      var it = items[i];
      if (it.status === 'done' && it.sig === sig) continue;
      it.status = 'working';
      it.note = '';
      updateRow(it);
      var res = null, fail = null;
      try { res = await processOne(it, o); } catch (ex) { fail = ex; }
      if (my !== gen) return; // a newer run took over
      if (res) {
        if (it.url) URL.revokeObjectURL(it.url);
        it.res = res;
        it.url = URL.createObjectURL(res.blob);
        it.status = 'done';
        it.sig = sig;
      } else {
        it.status = 'error';
        it.note = (fail && fail.message) || 'Something went wrong';
      }
      updateRow(it);
      updateSummary();
      await sleep(0);
    }
    updateSummary();
  }

  function scheduleRun() {
    clearTimeout(timer);
    timer = setTimeout(processAll, 250);
  }

  // ---------- rendering ----------
  function buildRow(it) {
    var li = document.createElement('li');
    li.className = 'row';
    li.setAttribute('data-id', it.id);
    var img = document.createElement('img');
    img.className = 'thumb';
    img.alt = '';
    img.src = it.thumbUrl;
    var meta = document.createElement('div');
    meta.className = 'meta';
    var nm = document.createElement('div');
    nm.className = 'name';
    nm.textContent = it.file.name;
    var st = document.createElement('div');
    st.className = 'stat';
    meta.appendChild(nm);
    meta.appendChild(st);
    var dl = document.createElement('a');
    dl.className = 'btn sm dl';
    dl.textContent = 'Download';
    dl.hidden = true;
    var rm = document.createElement('button');
    rm.className = 'x';
    rm.type = 'button';
    rm.setAttribute('aria-label', 'Remove ' + it.file.name);
    rm.setAttribute('data-rm', it.id);
    rm.textContent = '×';
    li.appendChild(img);
    li.appendChild(meta);
    li.appendChild(dl);
    li.appendChild(rm);
    return li;
  }

  function span(cls, text) {
    var s = document.createElement('span');
    if (cls) s.className = cls;
    s.textContent = text;
    return s;
  }

  function updateRow(it) {
    var li = list.querySelector('[data-id="' + it.id + '"]');
    if (!li) return;
    var st = li.querySelector('.stat');
    var dl = li.querySelector('.dl');
    st.textContent = '';
    dl.hidden = true;
    if (it.status === 'working') {
      st.textContent = 'Processing…';
    } else if (it.status === 'error') {
      st.appendChild(span('bad', it.note));
    } else if (it.status === 'pending') {
      st.textContent = it.note || fmtBytes(it.file.size) + ' · waiting';
    } else if (it.status === 'done') {
      var r = it.res;
      dl.hidden = false;
      dl.href = it.url;
      dl.setAttribute('download', r.name);
      if (kind === 'compress') {
        st.appendChild(document.createTextNode(fmtBytes(it.file.size) + ' → ' + fmtBytes(r.blob.size) + ' '));
        if (r.kept) {
          st.appendChild(span('', '· already optimized, original kept'));
        } else {
          var pct = Math.round((1 - r.blob.size / it.file.size) * 100);
          st.appendChild(span(pct > 0 ? 'good' : 'bad', pct > 0 ? '−' + pct + '%' : '+' + Math.abs(pct) + '%'));
        }
      } else if (kind === 'resize') {
        st.textContent = r.sw + '×' + r.sh + ' → ' + r.w + '×' + r.h + ' · ' + fmtBytes(r.blob.size);
      } else {
        st.textContent = (LABEL[r.inMime] || 'Image') + ' → ' + LABEL[r.mime] + ' · ' + fmtBytes(it.file.size) + ' → ' + fmtBytes(r.blob.size);
      }
    }
  }

  function render() {
    list.textContent = '';
    items.forEach(function (it) {
      list.appendChild(buildRow(it));
      updateRow(it);
    });
    updateSummary();
  }

  function updateSummary() {
    var done = items.filter(function (i) { return i.status === 'done'; });
    bar.hidden = items.length === 0;
    zipBtn.hidden = done.length < 2;
    if (!items.length) return;
    if (!done.length) {
      sum.textContent = items.length + (items.length === 1 ? ' file added' : ' files added');
      return;
    }
    var before = 0, after = 0;
    done.forEach(function (i) { before += i.file.size; after += i.res.blob.size; });
    var n = done.length + (done.length === 1 ? ' file' : ' files');
    if (kind === 'compress') {
      var pct = before ? Math.round((1 - after / before) * 100) : 0;
      sum.textContent = n + ' · ' + fmtBytes(before) + ' → ' + fmtBytes(after) + (pct > 0 ? ' (−' + pct + '%)' : '');
    } else {
      sum.textContent = n + ' ready';
    }
  }

  // ---------- events ----------
  function addFiles(fileList) {
    var arr = Array.prototype.slice.call(fileList || []);
    var skipped = 0;
    arr.forEach(function (f) {
      var t = typeOf(f);
      if (items.length >= MAX_FILES || !ALLOWED.test(t) || f.size > MAX_BYTES || f.size === 0) {
        skipped++;
        return;
      }
      items.push({ id: ++seq, file: f, status: 'pending', note: '', thumbUrl: URL.createObjectURL(f), srcP: null, res: null, url: null, sig: '' });
    });
    showErr(skipped ? skipped + (skipped === 1 ? ' file was' : ' files were') + ' skipped (unsupported type, over 50 MB, or more than ' + MAX_FILES + ' files).' : '');
    if (arr.length && items.length) {
      render();
      processAll();
    }
  }

  function removeItem(id) {
    for (var i = 0; i < items.length; i++) {
      if (items[i].id === id) {
        var it = items[i];
        if (it.url) URL.revokeObjectURL(it.url);
        URL.revokeObjectURL(it.thumbUrl);
        if (it.srcP) it.srcP.then(function (s) { if (s && s.close) s.close(); }, function () {});
        items.splice(i, 1);
        break;
      }
    }
    render();
  }

  function download(blob, name) {
    var u = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = u;
    a.download = name;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function () { URL.revokeObjectURL(u); }, 4000);
  }

  dz.addEventListener('click', function () { fileInput.click(); });
  dz.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      fileInput.click();
    }
  });
  dz.addEventListener('dragover', function (e) { e.preventDefault(); dz.classList.add('over'); });
  dz.addEventListener('dragleave', function () { dz.classList.remove('over'); });
  dz.addEventListener('drop', function (e) {
    e.preventDefault();
    dz.classList.remove('over');
    addFiles(e.dataTransfer && e.dataTransfer.files);
  });
  fileInput.addEventListener('change', function () {
    addFiles(fileInput.files);
    fileInput.value = '';
  });
  document.addEventListener('paste', function (e) {
    var files = e.clipboardData && e.clipboardData.files;
    if (files && files.length) addFiles(files);
  });
  optsEl.addEventListener('input', function () {
    syncOptsUi();
    if (items.length) scheduleRun();
  });
  list.addEventListener('click', function (e) {
    var b = e.target.closest ? e.target.closest('[data-rm]') : null;
    if (b) removeItem(+b.getAttribute('data-rm'));
  });
  clearBtn.addEventListener('click', function () {
    gen++;
    items.slice().forEach(function (it) {
      if (it.url) URL.revokeObjectURL(it.url);
      URL.revokeObjectURL(it.thumbUrl);
      if (it.srcP) it.srcP.then(function (s) { if (s && s.close) s.close(); }, function () {});
    });
    items = [];
    showErr('');
    render();
  });
  zipBtn.addEventListener('click', async function () {
    var used = {}, files = [];
    items.forEach(function (it) {
      if (it.status !== 'done') return;
      var n = it.res.name;
      if (used[n]) {
        var dot = n.lastIndexOf('.');
        var k = used[n]++;
        n = n.slice(0, dot) + '-' + k + n.slice(dot);
      } else {
        used[n] = 1;
      }
      files.push({ name: n, blob: it.res.blob });
    });
    if (!files.length) return;
    zipBtn.disabled = true;
    try {
      download(await makeZip(files), 'images.zip');
    } catch (ex) {
      showErr('Could not create the ZIP file.');
    }
    zipBtn.disabled = false;
  });

  syncOptsUi();
})();
