# Speed to Text

Ứng dụng web chuyển **audio/video -> transcript** bằng `faster-whisper`, hỗ trợ:
- Timestamp theo **segment**
- Timestamp theo **word** (word-level highlight)
- Xử lý file lớn bằng **async job** (`queued -> processing -> done/failed`)
- Giới hạn dung lượng file và thời lượng audio
- Tự dọn file upload cũ theo TTL

---

## 1) Kiến trúc tổng quan

### Backend (FastAPI)
- Nhận file upload
- Lưu file tạm vào `uploads/`
- Tạo job nền bằng `ThreadPoolExecutor`
- Worker chạy pipeline:
  1. Convert file về WAV mono 16k (FFmpeg)
  2. Validate duration
  3. Transcribe với `faster-whisper`
  4. Lưu kết quả JSON vào `transcripts/`
- Frontend poll trạng thái job để lấy kết quả

### Frontend (HTML/CSS/JS thuần)
- Upload file
- Gọi `POST /jobs`
- Poll `GET /jobs/{job_id}`
- Khi xong gọi `GET /jobs/{job_id}/result`
- Hiển thị transcript theo đoạn/từ, click segment để seek audio, highlight realtime theo `timeupdate`

---

## 2) Cấu trúc thư mục

```text
speed_to_text/
├─ app/
│  ├─ main.py
│  ├─ config.py
│  ├─ schemas.py
│  └─ services/
│     ├─ audio_service.py
│     ├─ transcribe_service.py
│     ├─ job_service.py
│     └─ cleanup_service.py
├─ web/
│  ├─ index.html
│  ├─ app.js
│  └─ styles.css
├─ uploads/
├─ transcripts/
├─ requirements.txt
├─ .env
└─ README.md
```

---

## 3) Yêu cầu môi trường

- Python 3.10+
- FFmpeg + FFprobe có trong PATH
- (Tuỳ chọn) GPU CUDA nếu muốn chạy nhanh hơn

### Kiểm tra FFmpeg trên Windows
```bash
where ffmpeg
where ffprobe
ffmpeg -version
ffprobe -version
```

Nếu chưa có, có thể cài nhanh:
```bash
winget install Gyan.FFmpeg
```

---

## 4) Cài đặt và chạy local

```bash
cd /d/speed_to_text
python -m venv venv
source venv/Scripts/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Mở trình duyệt:
- UI: `http://127.0.0.1:8000/`
- Swagger: `http://127.0.0.1:8000/docs`

---

## 5) Cấu hình `.env`

```env
MAX_FILE_SIZE_MB=200
MAX_AUDIO_DURATION_SEC=7200
WHISPER_MODEL_SIZE=small
WHISPER_DEVICE=cpu
WHISPER_COMPUTE_TYPE=int8
DEFAULT_LANGUAGE=vi
MAX_CONCURRENT_JOBS=2
UPLOAD_TTL_HOURS=24
CLEANUP_INTERVAL_MINUTES=30
```

Giải thích nhanh:
- `MAX_FILE_SIZE_MB`: giới hạn upload theo MB
- `MAX_AUDIO_DURATION_SEC`: giới hạn thời lượng audio sau convert
- `WHISPER_MODEL_SIZE`: model Whisper (`small`, `medium`, `large-v3`...)
- `WHISPER_DEVICE`: `cpu` hoặc `cuda`
- `WHISPER_COMPUTE_TYPE`: `int8`, `float16`...
- `DEFAULT_LANGUAGE`: ngôn ngữ nhận dạng mặc định (`vi`, `en`, ...)
- `MAX_CONCURRENT_JOBS`: số job chạy song song
- `UPLOAD_TTL_HOURS`: TTL file tạm trong `uploads/`
- `CLEANUP_INTERVAL_MINUTES`: chu kỳ cleanup daemon

---

## 6) API chính

## `POST /jobs`
Tạo job mới từ file upload.

- Content-Type: `multipart/form-data`
- Field: `file`

Response:
```json
{
  "job_id": "uuid",
  "status": "queued"
}
```

## `GET /jobs/{job_id}`
Lấy trạng thái job.

Response ví dụ:
```json
{
  "job_id": "uuid",
  "status": "processing",
  "error": null,
  "transcript_id": null
}
```

## `GET /jobs/{job_id}/result`
Lấy transcript khi job hoàn tất.
- Nếu chưa xong -> 409
- Nếu fail -> 400
- Nếu done -> trả `TranscriptResponse`

## `GET /transcripts/{transcript_id}`
Đọc lại transcript đã lưu từ `transcripts/`.

## `GET /health`
Health check server.

---

## 7) Format transcript output

```json
{
  "language": "vi",
  "duration": 126.53,
  "text": "full text...",
  "segments": [
    {
      "start": 1.2,
      "end": 3.8,
      "text": "xin chào mọi người",
      "words": [
        { "word": "xin", "start": 1.24, "end": 1.50 },
        { "word": "chào", "start": 1.51, "end": 1.95 }
      ]
    }
  ]
}
```

---

## 8) Giải thích cơ chế async job

1. Frontend upload file -> `POST /jobs`
2. Backend trả `job_id` ngay
3. Worker nền xử lý transcribe
4. Frontend poll `GET /jobs/{id}`
5. Khi `done`, frontend gọi `GET /jobs/{id}/result`

Lợi ích:
- Không timeout request dài
- Chạy được nhiều job đồng thời
- Dễ scale về sau (Redis/Celery/RQ)

---

## 9) Frontend hoạt động như thế nào

- `web/app.js`:
  - Upload file và gọi API tạo job
  - Poll trạng thái
  - Render segment + words
  - Highlight segment/word theo `audio.currentTime`
  - Click segment để seek đến đúng timestamp

---

## 10) Troubleshooting

### Lỗi `WinError 2: The system cannot find the file specified`
Nguyên nhân thường là thiếu `ffmpeg`/`ffprobe` trong PATH.

Cách xử lý:
```bash
where ffmpeg
where ffprobe
```
Nếu không thấy đường dẫn, cài FFmpeg và mở terminal mới.

### `413 File too large`
File vượt `MAX_FILE_SIZE_MB`.

### `413 Audio too long`
Audio vượt `MAX_AUDIO_DURATION_SEC`.

### `404 /favicon.ico`
Không ảnh hưởng chức năng, chỉ là chưa có icon.

---

## 11) Gợi ý cải tiến tiếp theo

- Cho phép chọn ngôn ngữ `vi/en/auto` ngay trên frontend
- Lưu metadata job vào DB thay vì RAM
- Dùng Redis + Celery cho production
- Thêm auth + rate limit theo user
- Export SRT/VTT subtitles

---

## 12) License

Bạn có thể thêm license tùy nhu cầu (MIT/Apache-2.0/...)
