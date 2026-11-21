# AERIS · LIVE-MAP v0

21/11/2026. File nào đang sống trên đường Android–SITL. Mục ghi NOT_CHECKED là chưa lần tới tận nơi.

## Phát hiện chính

Runtime mới nhất **không nằm ở một thư mục nào**. Nó được dựng lúc chạy từ một base đóng băng cộng một chuỗi capsule delta:

- Capsule mới nhất: `planning/native-console03/runtime/polygon-capsule.zip`, SHA `b2efcc48…`, gồm `manifest.json`, `changes.json`, `policy.py`.
- `manifest.base` = `99a987c3…`; `manifest.parent` = `557965…` (capsule NATIVE-E2E02). `changes.json` sửa 21 file trong `aeris_runtime/`.
- Chuỗi parent đầy đủ từ base tới capsule này: NOT_CHECKED.

Hệ quả cho A1: bước đầu tiên là vật chất hóa chuỗi này thành một cây nguồn phẳng và đối chiếu SHA với `manifest.resolved`, trước khi gom bất cứ thứ gì.

## Runtime host (Python)

| Vai trò | Vị trí | Ghi chú |
|---|---|---|
| Base đóng băng `99a987c3…` | NOT_CHECKED (nghi dưới `evidence/**/candidates/`) | Cần tìm đúng thư mục |
| Nguồn làm việc gần nhất dạng thư mục | `planning/betarc01/active/source/aeris_runtime/` | 101 module; có thể cũ hơn capsule |
| Runtime bản cài mới | `planning/betaandroid01/runtime/source/aeris_runtime/` | 110 module |
| Supervisor lượt mới nhất | `planning/betarc01/native-console03-specfix-supervisor.py` | SHA `2280db09…` |
| Luồng cài mới | `planning/betarc01/fresh-registry17/` | runner, avd_gate, guarded_transport |
| `aeris_runtime/` ở gốc repo | 63 file, 28/10 | Bản hợp nhất cũ; còn được `pilot/` và `native/mission-runtime` tham chiếu |
| Vật lý, AP stage | `pilot/betaintegrated01/runtime/` | physics.py, ap_stage.py |

## App Android

APK đang dùng: SHA `6ead6b3d…`, package `vn.rtr.aeris.betasim09`, Activity `vn.rtr.aeris.mission.ProductActivity`. Development-signed, khóa ở `.local/native31`.

Chuỗi build đọc từ các `build.py`:

1. `native/betasim-integrated01/` — nguồn Java và assets gốc (ProductActivity, InputJournal, FlightPads…).
2. `native/betasim-application09/` — phủ lên (1).
3. `native/nativejournal17/` — phủ lên (1), thêm JournalLifecycle17.
4. `planning/betaandroid01/native/` — đọc `planning/betarc01/active/source` và `evidence/nativejournal17/candidates`.

Bản build nào sinh ra đúng `6ead6b3d…`: NOT_CHECKED. `native/mission-runtime/` (`vn.rtr.aeris.mission`, CockpitActivity) là bản hợp nhất cũ hơn, không phải APK đang dùng.

## Cockpit trình duyệt (mốc READY gần nhất)

`pilot/autosurvey01/` (AUTO theo KML), dựa trên `pilot/aeris57/` và `pilot/simtrain53/`.

## Workbench web gốc

`app/`, `services/`, `tools/server.mjs`, `tests/`. Đóng băng từ 13/10; `npm start`.

## Không sống (lịch sử)

Các thư mục mốc khác trong `native/`, `pilot/`, `planning/`, gồm 52 bản sao cây `aeris_runtime`. Giữ nguyên byte cho tới khi A1 gắn tag lưu trữ.
