const fileInput = document.getElementById('fileInput');
const uploadBtn = document.getElementById('uploadBtn');
const statusEl = document.getElementById('status');
const audioPlayer = document.getElementById('audioPlayer');
const segmentsEl = document.getElementById('segments');

let transcriptSegments = [];

function formatTime(sec) {
  const s = Math.floor(sec % 60).toString().padStart(2, '0');
  const m = Math.floor((sec / 60) % 60).toString().padStart(2, '0');
  const h = Math.floor(sec / 3600).toString().padStart(2, '0');
  return `${h}:${m}:${s}`;
}

function renderSegments(segments) {
  segmentsEl.innerHTML = '';
  transcriptSegments = segments;

  segments.forEach((seg, idx) => {
    const div = document.createElement('div');
    div.className = 'segment';
    div.dataset.index = idx;
    div.dataset.start = seg.start;
    div.dataset.end = seg.end;

    const words = Array.isArray(seg.words) ? seg.words : [];
    const wordsHtml = words.length
      ? words
          .map(
            (w, wi) =>
              `<span class="word" data-seg-index="${idx}" data-word-index="${wi}" data-start="${Number(w.start || 0)}" data-end="${Number(w.end || 0)}">${w.word || ''}</span>`
          )
          .join(' ')
      : (seg.text || '');

    div.innerHTML = `
      <div class="time">[${formatTime(seg.start)} - ${formatTime(seg.end)}]</div>
      <div class="words">${wordsHtml}</div>
    `;

    div.addEventListener('click', () => {
      audioPlayer.currentTime = Number(seg.start || 0);
      audioPlayer.play();
    });

    segmentsEl.appendChild(div);
  });
}

function highlightCurrentSegment() {
  const t = audioPlayer.currentTime;
  const segmentNodes = segmentsEl.querySelectorAll('.segment');
  segmentNodes.forEach((node) => {
    const start = Number(node.dataset.start);
    const end = Number(node.dataset.end);
    const active = t >= start && t < end;
    node.classList.toggle('active', active);
  });

  const wordNodes = segmentsEl.querySelectorAll('.word');
  wordNodes.forEach((node) => {
    const start = Number(node.dataset.start);
    const end = Number(node.dataset.end);
    const active = t >= start && t < end;
    node.classList.toggle('active', active);
  });
}

audioPlayer.addEventListener('timeupdate', highlightCurrentSegment);

async function pollJob(jobId) {
  while (true) {
    const res = await fetch(`/jobs/${jobId}`);
    if (!res.ok) {
      throw new Error('Không lấy được trạng thái job');
    }

    const data = await res.json();
    statusEl.textContent = `Job ${jobId}: ${data.status}`;

    if (data.status === 'failed') {
      throw new Error(data.error || 'Job failed');
    }

    if (data.status === 'done') {
      const resultRes = await fetch(`/jobs/${jobId}/result`);
      if (!resultRes.ok) {
        throw new Error('Không lấy được transcript result');
      }
      const result = await resultRes.json();
      renderSegments(result.segments || []);
      return;
    }

    await new Promise((r) => setTimeout(r, 1500));
  }
}

uploadBtn.addEventListener('click', async () => {
  const file = fileInput.files?.[0];
  if (!file) {
    statusEl.textContent = 'Vui lòng chọn file';
    return;
  }

  uploadBtn.disabled = true;
  statusEl.textContent = 'Đang tạo job...';

  try {
    audioPlayer.src = URL.createObjectURL(file);

    const form = new FormData();
    form.append('file', file);

    const res = await fetch('/jobs', {
      method: 'POST',
      body: form,
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Tạo job thất bại');
    }

    const { job_id } = await res.json();
    await pollJob(job_id);
    statusEl.textContent = 'Hoàn tất';
  } catch (err) {
    statusEl.textContent = `Lỗi: ${err.message}`;
  } finally {
    uploadBtn.disabled = false;
  }
});
