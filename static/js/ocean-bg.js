(function () {
  const canvas = document.getElementById('oceanCanvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');

  let width = 0;
  let height = 0;
  let t = 0;
  const mouse = { x: -9999, y: -9999 };

  window.addEventListener('mousemove', (e) => {
    mouse.x = e.clientX;
    mouse.y = e.clientY;
  });

  function resize() {
    width = canvas.width = window.innerWidth;
    height = canvas.height = window.innerHeight;
  }
  window.addEventListener('resize', resize);
  resize();

  const nodes = Array.from({ length: 58 }, () => ({
    x: Math.random() * window.innerWidth,
    y: Math.random() * window.innerHeight,
    vx: (Math.random() - 0.5) * 0.45,
    vy: (Math.random() - 0.5) * 0.45,
    r: 1.4 + Math.random() * 1.8,
  }));

  function draw() {
    t += 0.008;
    ctx.globalCompositeOperation = 'source-over';
    ctx.fillStyle = '#000000';
    ctx.fillRect(0, 0, width, height);

    // Rich electric-blue aurora blooms
    ctx.globalCompositeOperation = 'screen';
    const g1 = ctx.createRadialGradient(
      width * (0.5 + Math.sin(t * 0.6) * 0.2),
      height * 0.08,
      0,
      width * 0.5,
      height * 0.12,
      width * 0.62
    );
    g1.addColorStop(0, 'rgba(0, 119, 255, 0.34)');
    g1.addColorStop(0.45, 'rgba(0, 240, 255, 0.12)');
    g1.addColorStop(1, 'rgba(0, 0, 0, 0)');
    ctx.fillStyle = g1;
    ctx.fillRect(0, 0, width, height);

    const g2 = ctx.createRadialGradient(
      width * (0.82 + Math.cos(t * 0.5) * 0.1),
      height * 0.85,
      0,
      width * 0.82,
      height * 0.85,
      width * 0.45
    );
    g2.addColorStop(0, 'rgba(0, 56, 255, 0.28)');
    g2.addColorStop(0.5, 'rgba(0, 183, 255, 0.09)');
    g2.addColorStop(1, 'rgba(0, 0, 0, 0)');
    ctx.fillStyle = g2;
    ctx.fillRect(0, 0, width, height);

    // Interactive electric-blue constellation mesh
    for (let i = 0; i < nodes.length; i++) {
      const n = nodes[i];
      n.x += n.vx;
      n.y += n.vy;
      if (n.x < 0 || n.x > width) n.vx *= -1;
      if (n.y < 0 || n.y > height) n.vy *= -1;

      const dxm = n.x - mouse.x;
      const dym = n.y - mouse.y;
      const distM = Math.hypot(dxm, dym);
      if (distM < 180) {
        ctx.strokeStyle = `rgba(0, 240, 255, ${(1 - distM / 180) * 0.45})`;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(n.x, n.y);
        ctx.lineTo(mouse.x, mouse.y);
        ctx.stroke();
      }

      for (let j = i + 1; j < nodes.length; j++) {
        const m = nodes[j];
        const dist = Math.hypot(n.x - m.x, n.y - m.y);
        if (dist < 145) {
          ctx.strokeStyle = `rgba(0, 140, 255, ${(1 - dist / 145) * 0.22})`;
          ctx.lineWidth = 0.8;
          ctx.beginPath();
          ctx.moveTo(n.x, n.y);
          ctx.lineTo(m.x, m.y);
          ctx.stroke();
        }
      }

      ctx.fillStyle = 'rgba(0, 240, 255, 0.72)';
      ctx.beginPath();
      ctx.arc(n.x, n.y, n.r, 0, Math.PI * 2);
      ctx.fill();
    }

    ctx.globalCompositeOperation = 'source-over';
    requestAnimationFrame(draw);
  }

  requestAnimationFrame(draw);
})();
