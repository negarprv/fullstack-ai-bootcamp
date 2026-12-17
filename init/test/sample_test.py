"""Sample tests of the media desk, one per step. Run them from the project folder:

    python -m unittest test.sample_test
"""

import base64
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(HERE)]  # the project, and fake_media.py next to this file

import httpx2  # noqa: E402
import openai  # noqa: E402

from fake_media import MP4_BYTES, FakeMedia  # noqa: E402
from media import detect_type, to_part  # noqa: E402
from desk import attach, choose_model  # noqa: E402
from studio import start_video, to_srt, transcribe, wait_for_video  # noqa: E402

PACKAGE = ROOT / "package"
CONFIG = json.loads((ROOT / "models.json").read_text(encoding="utf-8"))


class SampleTests(unittest.TestCase):
    def setUp(self):
        self.media = FakeMedia(api_key="sk-sample").start()
        self.client = openai.OpenAI(api_key="sk-sample", base_url=self.media.base_url, max_retries=0)
        self.http = httpx2.Client(base_url=self.media.base_url, headers={"Authorization": "Bearer sk-sample"})

    def tearDown(self):
        self.http.close()
        self.client.close()
        self.media.stop()

    def test_step1_detect_type_reads_thumbnail_bytes_not_its_name(self):
        self.assertEqual(detect_type((PACKAGE / "thumb.png").read_bytes()), "image/jpeg")

    def test_step2_to_part_builds_parts_of_sample_package(self):
        def b64(name):
            return base64.b64encode((PACKAGE / name).read_bytes()).decode("ascii")

        self.assertEqual(to_part((PACKAGE / "thumb.png").read_bytes(), "thumb.png"),
                         {"type": "image_url",
                          "image_url": {"url": f"data:image/jpeg;base64,{b64('thumb.png')}", "detail": "auto"}})
        self.assertEqual(to_part((PACKAGE / "brief.pdf").read_bytes(), "brief.pdf"),
                         {"type": "file",
                          "file": {"filename": "brief.pdf", "file_data": f"data:application/pdf;base64,{b64('brief.pdf')}"}})
        self.assertEqual(to_part((PACKAGE / "voice.wav").read_bytes(), "voice.wav"),
                         {"type": "input_audio", "input_audio": {"data": b64("voice.wav"), "format": "wav"}})

    def test_step3_attach_uploads_a_large_pdf_only_once(self):
        big_brief = b"%PDF-1.7\n" + bytes(6_400_000)
        uploads = {}
        first = attach(self.client, big_brief, "brief.pdf", uploads)
        second = attach(self.client, big_brief, "brief.pdf", uploads)
        self.assertEqual(len(self.media.requests_to("/files")), 1)
        self.assertEqual(first, {"type": "file", "file": {"file_id": "file-1"}})
        self.assertEqual(second, first)

    def test_step4_choose_model_picks_vision_model_for_sample_request(self):
        content = [{"type": "text", "text": "یک عنوان بنویس."}, to_part((PACKAGE / "brief.pdf").read_bytes(), "brief.pdf"),
                   to_part((PACKAGE / "thumb.png").read_bytes(), "thumb.png")]
        messages = [{"role": "system", "content": "You help creators."}, {"role": "user", "content": content}]
        self.assertEqual(choose_model(messages, CONFIG["chat"]), "nava-vision")

    def test_step5_transcribe_returns_timed_segments(self):
        segments = transcribe(self.client, CONFIG["transcribe"], (PACKAGE / "voice.wav").read_bytes(), "voice.wav")
        self.assertEqual(segments, [{"start": 0.0, "end": 2.5, "text": "سلام به همه."},
                                    {"start": 2.5, "end": 5.0, "text": "این ویدیو آزمایشی است."}])

    def test_step6_to_srt_numbers_cues_and_formats_times(self):
        segments = [{"start": 0.0, "end": 2.5, "text": " سلام به همه. "}, {"start": 2.5, "end": 2.5, "text": "هیچ"},
                    {"start": 62.0004, "end": 65.25, "text": "این ویدیو آزمایشی است."}]
        self.assertEqual(to_srt(segments), "1\n00:00:00,000 --> 00:00:02,500\nسلام به همه.\n\n"
                                           "2\n00:01:02,000 --> 00:01:05,250\nاین ویدیو آزمایشی است.\n\n")

    def test_step7_start_video_returns_job_id(self):
        self.assertEqual(start_video(self.http, CONFIG["video"], "A six-second teaser.", 6), "video_1")

    def test_step8_wait_for_video_returns_teaser_after_polling(self):
        now, sleeps = [0.0], []

        def sleep(seconds):
            sleeps.append(seconds)
            now[0] += seconds

        video_id = start_video(self.http, CONFIG["video"], "A six-second teaser.", 6)
        teaser = wait_for_video(self.http, video_id, interval=2.0, sleep=sleep, clock=lambda: now[0])
        self.assertEqual(teaser, MP4_BYTES)
        self.assertEqual(sleeps, [2.0, 2.0])


if __name__ == "__main__":
    unittest.main()
