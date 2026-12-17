// Preparación reversible: la foto original se conserva hasta que el usuario elige mejorarla.
window.prepararFotoUml = async function (original, giro = 0, manuscrito = false) {
  if (!original || original.size > 10 * 1024 * 1024) throw new Error('La imagen debe pesar menos de 10 MB.');
  if (!giro && !manuscrito) return original;
  const url = URL.createObjectURL(original);
  try {
    const img = new Image();
    await new Promise((resolve, reject) => { img.onload = resolve; img.onerror = reject; img.src = url; });
    const factor = Math.min(1, 1920 / Math.max(img.naturalWidth, img.naturalHeight));
    const w = Math.max(1, Math.round(img.naturalWidth * factor));
    const h = Math.max(1, Math.round(img.naturalHeight * factor));
    const canvas = document.createElement('canvas');
    const vertical = giro % 180 !== 0;
    canvas.width = vertical ? h : w;
    canvas.height = vertical ? w : h;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.translate(canvas.width / 2, canvas.height / 2);
    ctx.rotate(giro * Math.PI / 180);
    // Contraste suave, sin binarización que podría borrar multiplicidades o trazos claros.
    if (manuscrito) ctx.filter = 'grayscale(1) contrast(1.28) brightness(1.04)';
    ctx.drawImage(img, -w / 2, -h / 2, w, h);
    const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/jpeg', 0.95));
    if (!blob || blob.size > 10 * 1024 * 1024) throw new Error('No se pudo preparar la imagen.');
    return new File([blob], 'foto-uml.jpg', {type: 'image/jpeg'});
  } finally { URL.revokeObjectURL(url); }
};
