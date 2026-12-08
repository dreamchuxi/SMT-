/**
 * [INPUT]: 依赖全局板卡对象 B 与转义函数 E / natural，读取每块板的 size、holes、silk、parts、pads。
 * [OUTPUT]: 提供 box(part, size, side) 与 svg(boardId, side, activeSet, labelSet, options) 渲染函数。
 * [POS]: src/ 的纯前端矢量投影核心，被 build_app.py 内联注入 app.template.html，不依赖外部库。
 * [PROTOCOL]: Update this header on change, then check GEMINI.md
 */
function box(i, size, side) {
  const [W, H] = Array.isArray(size) ? size : [size, size];
  const cx = side === 'B' ? W - i.x : i.x;
  const cy = H - i.y;
  const ps = i.pads.length
    ? i.pads.flatMap((p) => {
        const a = (p.angle * Math.PI) / 180;
        const dx = (Math.abs(Math.cos(a)) * p.w + Math.abs(Math.sin(a)) * p.h) / 2;
        const dy = (Math.abs(Math.sin(a)) * p.w + Math.abs(Math.cos(a)) * p.h) / 2;
        const x = side === 'B' ? W - p.x : p.x;
        const y = H - p.y;
        return [
          [x - dx, y - dy],
          [x + dx, y + dy],
        ];
      })
    : [
        [cx - 1, cy - 1],
        [cx + 1, cy + 1],
      ];
  return [
    Math.min(...ps.map((a) => a[0])),
    Math.min(...ps.map((a) => a[1])),
    Math.max(...ps.map((a) => a[0])),
    Math.max(...ps.map((a) => a[1])),
  ];
}

function svg(id, side, active, labels, opt = {}) {
  const b = B[id];
  const sz = b.size;
  const [BW, BH] = Array.isArray(sz) ? sz : [sz, sz];
  const m = side === 'B';
  const parts = b.parts.filter((i) => i.side === side).sort(natural);
  const small = Math.min(BW, BH) < 30;
  const out = [];
  const used = [];
  const boxes = parts.map((i) => box(i, [BW, BH], side));
  const fp = opt.focus ? parts.find((i) => i.ref === opt.focus) : null;

  let view = [-1.2, -1.2, BW + 2.4, BH + 2.4];
  if (fp) {
    const [l, t, r, bt] = box(fp, [BW, BH], side);
    const span = Math.min(Math.min(BW, BH) + 2, Math.max(small ? 9 : 15, r - l + 7, bt - t + 7));
    view = [
      Math.max(-1, Math.min(BW + 1 - span, (l + r - span) / 2)),
      Math.max(-1, Math.min(BH + 1 - span, (t + bt - span) / 2)),
      span,
      span,
    ];
  }

  const labelScale = small ? 0.65 : labels.size < 20 ? 1.55 : 1.22;
  const markScale = small ? 0.26 : 0.52;

  out.push(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="' +
      view.join(' ') +
      '" role="img" aria-label="PCB 焊盘定位图"><rect x="0" y="0" width="' +
      BW +
      '" height="' +
      BH +
      '" rx=".55" fill="#eff3ea" stroke="#52746b" stroke-width=".28"/>'
  );
  // EDA 右手坐标系映射至 SVG 视图；背面水平镜像以匹配实板左右翻面视角
  out.push('<g transform="matrix(' + (m ? -1 : 1) + ' 0 0 -1 ' + (m ? BW : 0) + ' ' + BH + ')">');
  if (opt.silk !== false && b.silk && b.silk[side]) {
    out.push('<g color="#9eada3" opacity=".78" stroke-linecap="round" stroke-linejoin="round">' + b.silk[side] + '</g>');
  }
  for (const h of b.holes || []) {
    out.push('<circle cx="' + h[0] + '" cy="' + h[1] + '" r="1.6" fill="#fff" stroke="#61776e" stroke-width=".22"/>');
  }
  for (const i of parts) {
    const on = active.has(i.ref);
    const col = on ? '#087769' : '#adbaad';
    out.push('<g data-ref="' + E(i.ref) + '"><title>' + E(i.ref + ' · ' + i.model) + '</title>');
    for (const p of i.pads) {
      const dot = on && i.marker && p.n === i.key;
      const fill = dot ? '#c26100' : col;
      out.push('<g transform="translate(' + p.x + ' ' + p.y + ') rotate(' + p.angle + ')">');
      out.push(
        '<rect x="' +
          -p.w / 2 +
          '" y="' +
          -p.h / 2 +
          '" width="' +
          p.w +
          '" height="' +
          p.h +
          '" rx="' +
          (['C', 'O'].includes(p.shape) ? Math.min(p.w, p.h) / 2 : 0) +
          '" fill="' +
          fill +
          '"/>'
      );
      if (p.drill) {
        out.push('<circle r="' + p.drill / 2 + '" fill="#fff"/>');
      }
      out.push('</g>');
    }
    out.push('</g>');
  }
  out.push('</g>');

  const chosen = parts.filter((i) => active.has(i.ref));
  for (const i of chosen) {
    const [l, t, r, bt] = box(i, [BW, BH], side);
    const pad = small ? 0.2 : 0.33;
    out.push(
      '<rect data-ref="' +
        E(i.ref) +
        '" x="' +
        (l - pad) +
        '" y="' +
        (t - pad) +
        '" width="' +
        (r - l + 2 * pad) +
        '" height="' +
        (bt - t + 2 * pad) +
        '" rx="' +
        pad +
        '" fill="none" stroke="#136c63" stroke-width="' +
        (small ? 0.09 : 0.17) +
        '"/>'
    );
    if (i.marker && (fp || opt.markers || chosen.length <= 3)) {
      const p = i.pads.find((tpad) => tpad.n === i.key);
      if (p) {
        const xx = m ? BW - p.x : p.x;
        const yy = BH - p.y;
        const rad = Math.min(markScale, Math.max(0.14, Math.min(p.w, p.h) * 0.4));
        out.push(
          '<circle cx="' +
            xx +
            '" cy="' +
            yy +
            '" r="' +
            rad +
            '" fill="#ffcc60" stroke="#6b3400" stroke-width="' +
            rad * 0.35 +
            '"/>'
        );
      }
    }
  }

  // 避让式标签布局：优先靠近焊盘组中心，同时避开其他标签与器件包围盒
  function overlap(a, b2) {
    return (
      Math.max(0, Math.min(a[2], b2[2]) - Math.max(a[0], b2[0])) *
      Math.max(0, Math.min(a[3], b2[3]) - Math.max(a[1], b2[1]))
    );
  }
  for (const i of parts.filter((item) => labels.has(item.ref))) {
    const [l, t, r, bt] = box(i, [BW, BH], side);
    const x = (l + r) / 2;
    const y = (t + bt) / 2;
    const fs = labelScale;
    const w = (i.ref.length * 0.65 + 1) * fs;
    const h = 1.5 * fs;
    let best;
    let score = 1e9;
    for (const dist of [0.25, 1.4, 3, 5, 7, 10, 14, 18, 22]) {
      for (let k = 0; k < 16; k++) {
        const ang = (((k * 7) % 16) * Math.PI) / 8;
        const co = Math.cos(ang);
        const si = Math.sin(ang);
        const ds =
          dist * fs +
          Math.min((r - l + fs) / 2 / (Math.abs(co) + 0.001), (bt - t + fs) / 2 / (Math.abs(si) + 0.001));
        const cx = Math.max(view[0] + w / 2 + 0.25, Math.min(view[0] + view[2] - w / 2 - 0.25, x + (ds + w * 0.28) * co));
        const cy = Math.max(view[1] + h / 2 + 0.25, Math.min(view[1] + view[3] - h / 2 - 0.25, y + (ds + h * 0.48) * si));
        const bb = [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2];
        const cost =
          Math.hypot(cx - x, cy - y) / fs +
          used.reduce((s, u) => s + (overlap(bb, u) * 1700) / (fs * fs), 0) +
          boxes.reduce((s, u) => s + (overlap(bb, u) * 2) / (fs * fs), 0);
        if (cost < score) {
          score = cost;
          best = [cx, cy, bb];
        }
      }
    }
    const [cx, cy, bb] = best;
    used.push(bb);
    out.push(
      '<g data-ref="' +
        E(i.ref) +
        '"><path d="M' +
        x +
        ' ' +
        y +
        ' L' +
        cx +
        ' ' +
        cy +
        '" stroke="#435c55" stroke-width="' +
        fs * 0.13 +
        '"/><rect x="' +
        bb[0] +
        '" y="' +
        bb[1] +
        '" width="' +
        w +
        '" height="' +
        h +
        '" rx="' +
        fs * 0.32 +
        '" fill="' +
        (i.optional ? '#754718' : '#153f3e') +
        '"/><text x="' +
        cx +
        '" y="' +
        (cy + 0.34 * fs) +
        '" font-size="' +
        fs +
        '" font-weight="700" text-anchor="middle" fill="white">' +
        E(i.ref) +
        '</text></g>'
    );
  }
  out.push('</svg>');
  return out.join('');
}
