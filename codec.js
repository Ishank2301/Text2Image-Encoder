const get = id => document.getElementById(id);
const canvas = get("grid"), ctx = canvas.getContext("2d"), text = get("text");
const status = get("status"), save = get("save");
function settings() {
  const colors = [get("zero").value, get("one").value];
  if (colors[0] === colors[1]) throw Error("Choose two different colors.");
  return {colors, size: Number(get("size").value)};
}
function encode() {
  save.hidden = true;
  try {
    const {colors, size} = settings();
    const bytes = new TextEncoder().encode(text.value);
    const side = Math.ceil(Math.sqrt(bytes.length * 8));
    if (!side || bytes.includes(0)) throw Error("Enter text without NUL characters.");
    if (side > 1024 || side * size > 4096) throw Error("Reduce the text length or scale.");
    canvas.width = canvas.height = side * size;
    ctx.fillStyle = colors[0];
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = colors[1];
    for (let i = 0; i < bytes.length * 8; i++) {
      if (bytes[i >> 3] & (128 >> (i % 8))) ctx.fillRect(i % side * size, Math.floor(i / side) * size, size, size);
    }
    save.href = canvas.toDataURL();
    save.hidden = false;
    status.textContent = bytes.length + " bytes · " + canvas.width + " × " + canvas.height + " px";
  } catch (error) { status.textContent = error.message; }
}
get("upload").onchange = async event => {
  const file = event.target.files[0];
  if (!file) return;
  event.target.value = "";
  try {
    const {colors, size} = settings();
    const palette = colors.map(hex => parseInt(hex.slice(1), 16));
    const header = new DataView(await file.slice(0,24).arrayBuffer());
    const width = header.getUint32(16), side = width / size;
    if (header.getUint32(0) !== 0x89504e47 || !width || width !== header.getUint32(20) ||
        width > 4096 || side > 1024 || !Number.isInteger(side) || file.size > 16000000) throw Error();
    const image = await createImageBitmap(file);
    const tmp = document.createElement("canvas");
    tmp.width = tmp.height = side;
    const context = tmp.getContext("2d");
    context.imageSmoothingEnabled = false;
    context.drawImage(image, 0, 0, side, side);
    image.close();
    const data = context.getImageData(0,0,side,side).data;
    const bytes = new Uint8Array(Math.ceil(side * side / 8));
    for (let i = 0; i < side * side; i++) {
      const j = 4 * i;
      const bit = palette.indexOf(data[j] * 65536 + data[j+1] * 256 + data[j+2]);
      if (bit < 0) throw Error();
      bytes[i >> 3] |= bit << (7 - i % 8);
    }
    const result = new TextDecoder("utf-8", {fatal:true, ignoreBOM:true}).decode(bytes).replace(/\0+$/, "");
    if (!result || result.includes("\0") || Math.ceil(Math.sqrt(new TextEncoder().encode(result).length * 8)) !== side) throw Error();
    text.value = result;
    encode();
    status.textContent = "Decoded successfully. " + status.textContent;
  } catch { status.textContent = "Check the PNG, colors and scale and try again."; }
};
get("encode").onclick = encode;
for (const field of document.querySelectorAll("textarea,select,input[type=color]")) field.oninput = () => {
  save.hidden = true;
  status.textContent = "Select Encode to update the preview.";
};
encode();
