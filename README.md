# AERIS · Phần mềm điều khiển UAV (GCS) của RtR

AERIS là trạm điều khiển mặt đất độc lập cho máy bay Hera, đích cài là tay cầm HeraHub 2.0 (Android 13). Workflow đầu tiên là khảo sát và lập nhiệm vụ. Firmware đối chiếu: ArduCopter 4.7.1 qua MAVLink.

**Trạng thái 02/12/2026:** engineering alpha. Chạy được trên Android emulator + ArduPilot SITL trong các mốc riêng lẻ; beta tích hợp chưa đạt; chưa chạy trên HeraHub hay máy bay thật. Chi tiết: [đánh giá dự án](docs/ASSESSMENT-2026-12-02.md) · [trạng thái hiện hành](docs/STATE.md).

## Bắt đầu

Cần Node 22, Python 3.10+ và một trình biên dịch C.

```sh
make -C stack check     # nguồn gốc byte, cú pháp, cổng import, test; khoảng 10 giây
npm test                # workbench web cũ (app/, services/); một số test cần ≥ 20 GiB đĩa trống
```

## Bố cục

| Thư mục | Vai trò |
|---|---|
| `stack/` | **Thân chính.** Runtime host, host companion Node, nguồn app Android, kernel vật lý. Dựng từ bản niêm phong, mọi sửa đổi ghi trong `stack/CHANGES.json`. Xem [stack/README.md](stack/README.md) |
| `docs/` | Kiến trúc (ADR), hợp đồng, runbook, [STATE](docs/STATE.md), [yêu cầu sản phẩm v1](docs/product/BASELINE-v1.md) |
| `app/`, `services/`, `tools/`, `tests/` | Workbench web gốc (Plan → Fly → Review), đóng băng từ 13/10 |
| `delivery/*.md` | Báo cáo nghiệm thu từng mốc (lịch sử) |
| `sot/`, `hardware/`, `research/`, `reference/`, `geodata/` | Nguồn sự thật, hồ sơ phần cứng, nghiên cứu, đặc tả MAVLink, dữ liệu địa lý |
| `evidence/` | Fixture test và gói bằng chứng chọn lọc; dữ liệu thô nằm trên máy bằng chứng |

Các thư mục mốc cũ (`planning/`, `pilot/`, `native/`, `aeris_runtime/`, `delivery/<thư mục con>`) đã rời khỏi HEAD và được lưu nguyên vẹn trong tag `archive/pre-takeover`:

```sh
git show archive/pre-takeover:planning/betarc01/FRESH-INSTALL-BETA.md
git worktree add ../aeris-archive archive/pre-takeover   # xem toàn bộ cây cũ
```

## Hai làn chạy

`AERIS_LANE=fast` cho phát triển hằng ngày: giữ guard trên đường bay (journal, fsync, sàn đĩa, hạn publication 250 ms) nhưng không qua quỹ metadata và escrow. Mặc định là làn niêm phong, làn duy nhất được dùng làm căn cứ nghiệm thu. Xem [ADR-116](docs/ADR-116-TWO-LANES.md).

## Quy tắc

- Đọc [AGENTS.md](AGENTS.md) trước khi sửa mã.
- Không nới guard an toàn. Không xóa bằng chứng. Test chưa chạy ghi NOT_CHECKED.
- ACK không phải là thực thi; kết quả SITL không chứng nhận máy bay thật.
- Push lên `main`, tag phát hành, ký APK và mọi thao tác với thiết bị thật cần chủ dự án duyệt.
