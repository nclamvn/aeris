# ADR-118 · Dọn cây Git về một thân chính

02/12/2026 · Chấp nhận (chủ dự án đồng ý tái cấu trúc ngày 24/11/2026 và yêu cầu dọn nợ kỹ thuật ngày 02/12/2026).

## Quyết định

1. Gắn tag `archive/pre-takeover` tại `d05ee7c`, commit cuối còn theo dõi mọi thư mục mốc.
2. Gỡ khỏi HEAD (không xóa trên đĩa): `planning/`, `pilot/`, `aeris_runtime/`, `native/` trừ `native/diagnostic/`, và các thư mục con của `delivery/`. Số file theo dõi giảm từ 24.529 xuống khoảng 3.860.
3. Thêm các thư mục trên vào `.gitignore`. Việc mới đi vào `stack/` và `docs/`.
4. Chép tài liệu còn dùng sang `docs/`: yêu cầu sản phẩm v1 (`docs/product/BASELINE-v1.md`) và kế hoạch beta cài mới (`docs/history/`). README cũ chuyển vào `docs/history/`.

## Bảo toàn

- Số file trên đĩa của năm nhóm thư mục được đếm trước và sau khi gỡ: không đổi.
- Mọi byte đã từng commit vẫn nằm trong lịch sử Git và trong tag.
- Lịch sử không bị viết lại; kích thước `.git` không đổi.

## Lưu ý vận hành

- Trên máy bằng chứng, **không** checkout tag lưu trữ hay commit cũ trong thư mục làm việc chính: khi quay lại HEAD, Git sẽ xóa các file đang theo dõi ở commit cũ. Dùng `git worktree add ../aeris-archive archive/pre-takeover`.
- Nhiều liên kết trong `delivery/*.md` và `docs/*` cũ trỏ tới `planning/...`; trên GitHub, đọc chúng qua tag.
- `stack/tools/build_stack.py --check` dựng lại từ nguồn niêm phong khi có mặt trên máy bằng chứng; ở bản clone sạch nó chỉ kiểm byte theo `MANIFEST.json` và `CHANGES.json`.
