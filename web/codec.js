const el = id => document.getElementById(id);
const text = el('text'), output = el('status'), save = el('save'), preview = el('grid');
const controls = ['encode', 'file', 'upload', 'one', 'zero', 'size', 'text'].map(el);
let registry;
function lock(value) { controls.forEach(control => {control.disabled = value;}); }
function hint() {
  el('hint').textContent = 'UTF-8 · ' + registry.scales[el('size').value].toLocaleString() +
    ' bytes at this scale · 3 MiB upload limit';
}
function reset() {
  if (preview.src.startsWith('blob:')) URL.revokeObjectURL(preview.src);
  preview.removeAttribute('src');
  save.removeAttribute('href');
  preview.hidden = save.hidden = true;
  output.textContent = '';
}
async function submit(action, body) {
  reset();
  lock(true);
  output.textContent = 'Processing…';
  try {
    if (!body || body.size > 3145728) throw Error('Choose a file up to 3 MiB.');
    if (action === 'encode') {
      const count = new TextEncoder().encode(body).length;
      if (count > registry.scales[el('size').value] || body.includes(String.fromCharCode(0)))
        throw Error('Shorten the text, reduce the scale or remove NUL characters.');
    }
    const response = await fetch('/api/' + action, {
      method:'POST', body,
      headers:{'X-Doc2Pixel':'1','X-Scale':el('size').value,'X-One':el('one').value,'X-Zero':el('zero').value},
      signal:AbortSignal.timeout(30000), cache:'no-store',
    });
    if (response.status === 413) throw Error('File too large or empty. Choose a smaller nonempty file.');
    if (response.status === 503) throw Error('The codec is unavailable. Please retry later.');
    if (response.status === 422) throw Error(action === 'decode'
      ? 'Choose the original, complete PNG and matching colors and scale.'
      : action === 'import' ? 'Use a valid UTF-8 text file or a DOCX containing a main document.'
      : 'Check the colors, scale and UTF-8 text.');
    if (!response.ok) throw Error('Conversion failed. Please try again.');
    if (action === 'encode') {
      preview.src = URL.createObjectURL(await response.blob());
      await preview.decode();
      save.href = preview.src;
      preview.hidden = save.hidden = false;
      output.textContent = new TextEncoder().encode(body).length + ' bytes · ' + preview.naturalWidth + ' × ' + preview.naturalHeight + ' px';
    } else {
      text.value = (await response.json()).text;
      output.textContent = action === 'decode' ? 'Decoded successfully.' : 'Text imported. Select Encode to create a PNG.';
    }
  } catch (error) { output.textContent = error.message || 'Conversion failed.'; }
  finally { lock(false); }
}
el('encode').onclick = () => submit('encode', text.value);
for (const [id, action] of [['file','import'],['upload','decode']]) {
  el(id).onchange = event => {
    const file = event.target.files[0];
    event.target.value = '';
    if (file) submit(action, file);
  };
}
for (const id of ['text','one','zero','size']) el(id).oninput = reset;
el('size').onchange = hint;
lock(true);
try {
  const response = await fetch('/api/health', {cache:'no-store', signal:AbortSignal.timeout(15000)});
  registry = await response.json();
  if (!response.ok || registry.octets !== 256) throw Error();
  for (const scale of Object.keys(registry.scales)) el('size').add(new Option(scale, scale));
  el('size').value = '2';
  hint();
  lock(false);
} catch {
  el('hint').textContent = 'Cannot reach the codec registry. Reload to retry.';
}
