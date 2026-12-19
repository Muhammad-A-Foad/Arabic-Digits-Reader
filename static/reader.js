const get = id => document.getElementById(id);
const scanner = get('scanner');
const video = scanner.querySelector('video');
const file = get('file');
const drop = get('drop');
const message = get('message');
let submitting = false;

// Every input uses the same Flask form and the same saved model.
function submitImage(image) {
  if (!image || submitting) return;
  if (!['image/jpeg', 'image/png'].includes(image.type)) {
    message.textContent = 'Choose a JPEG or PNG image.';
    return;
  }
  if (image.size >= 8 * 1024 * 1024) {
    message.textContent = 'Choose an image smaller than 8 MB.';
    return;
  }
  const transfer = new DataTransfer();
  transfer.items.add(image);
  file.files = transfer.files;
  submitting = true;
  drop.textContent = 'Reading your digit…';
  message.textContent = '';
  get('reader').requestSubmit();
}

get('tips').onclick = () => get('guide').showModal();
get('upload-file').onclick = () => file.click();
file.onchange = () => submitImage(file.files[0]);
get('native').onchange = event => submitImage(event.target.files[0]);
drop.ondragover = event => {
  event.preventDefault();
  drop.classList.add('active');
};
drop.ondragleave = () => drop.classList.remove('active');
drop.ondrop = event => {
  event.preventDefault();
  drop.classList.remove('active');
  submitImage(event.dataTransfer.files[0]);
};
for (const button of document.querySelectorAll('[data-digit]')) {
  button.onclick = async () => {
    try {
      const response = await fetch(button.querySelector('img').src);
      if (!response.ok) throw new Error();
      submitImage(new File([await response.blob()], 'sample.png', {type: 'image/png'}));
    } catch {
      message.textContent = 'Sample unavailable. Try uploading an image.';
    }
  };
}

let session = 0;
function stopCamera() {
  session++;
  video.srcObject?.getTracks().forEach(track => track.stop());
  video.srcObject = null;
  get('capture').disabled = true;
}
scanner.onclose = stopCamera;
get('close').onclick = () => scanner.close();
get('fallback').onclick = () => {
  scanner.close();
  stopCamera();
  get('native').click();
};
window.addEventListener('pagehide', stopCamera);
window.addEventListener('pageshow', event => {
  if (event.persisted && submitting) location.replace('/');
});

get('open').onclick = async () => {
  const current = ++session;
  scanner.showModal();
  get('hint').textContent = 'Waiting for camera permission…';
  if (!navigator.mediaDevices?.getUserMedia) {
    get('hint').textContent = 'Live scanning needs HTTPS and a supported browser. Use a photo instead.';
    return;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({video: {facingMode: {ideal: 'environment'}}});
    if (session !== current || !scanner.open) {
      stream.getTracks().forEach(track => track.stop());
      return;
    }
    video.srcObject = stream;
    await video.play();
    if (session !== current) return;
    get('hint').textContent = 'Keep one digit inside the orange square.';
    get('capture').disabled = false;
  } catch {
    if (session !== current) return;
    stopCamera();
    get('hint').textContent = 'Camera unavailable. Allow camera access in browser settings or use a photo.';
  }
};

get('capture').onclick = () => {
  // The square video uses object-fit: cover. Crop just the visible guide.
  const width = video.videoWidth;
  const height = video.videoHeight;
  const side = Math.min(width, height) * 0.76;
  if (!side) return;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = Math.min(1024, Math.round(side));
  canvas.getContext('2d').drawImage(video, (width-side)/2, (height-side)/2,
    side, side, 0, 0, canvas.width, canvas.height);
  scanner.close();
  canvas.toBlob(blob => {
    if (blob) submitImage(new File([blob], 'scan.jpg', {type:'image/jpeg'}));
    else message.textContent = 'Could not capture the image. Please try again.';
  }, 'image/jpeg', 0.95);
};

if (document.querySelector('.original') && window.matchMedia('(max-width:760px)').matches) {
  get('result').scrollIntoView({block:'center'});
}
