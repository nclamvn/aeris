# ADR-115 · Một thân chính `stack/` dựng từ bản niêm phong

24/11/2026 · Chấp nhận (chủ dự án đồng ý tái cấu trúc ngày 24/11/2026).

## Bối cảnh

Runtime mới nhất không tồn tại dưới dạng thư mục. Nó được dựng lúc chạy từ base `99a987c3…` cộng chuỗi capsule delta. Bản thư mục gần nhất, `planning/betarc01/active/source`, đã cũ: 48 file khác nội dung và thiếu 62 file so với bản niêm phong `b2efcc48…`. Repo có 52 bản sao cây `aeris_runtime`.

## Quyết định

1. Dựng `stack/` từ chính các nguồn niêm phong, không từ thư mục làm việc. Mọi file runtime phải bằng SHA trong manifest của capsule tương ứng; mọi file Android phải bằng SHA trong biên nhận build APK `6ead6b3d…`.
2. Bước đầu (M1.1) giữ nguyên byte và nguyên đường dẫn module. Đổi tên và tách gốc dữ liệu là bước riêng (M1.2), để lịch sử Git luôn có một mốc đối chiếu đúng byte.
3. Từ M1.2, mọi thay đổi runtime và Android diễn ra trong `stack/`. Thư mục mốc cũ chỉ đọc và sẽ vào tag `archive/pre-takeover`.

## Chuỗi capsule đã kiểm

a7 → a8 → a9 (`beta-clean-01`) → native-e2e01 → r1 → r2 → r3 → r4 → native-e2e02 → native-console03. Cấp a7 và a8 độc lập (delta áp lên base); các cấp sau kế thừa cha. Liên kết giữa các cấp được kiểm bằng trường `parent`.

## Hệ quả

- Bộ nạp gốc gọi `diskutil` và kiểm block APFS, nên chỉ chạy trên macOS. `stack/tools/_resolve_chain.py` tái hiện phần nội dung của bộ nạp để dựng trên mọi máy; phần kiểm cấp phát host vẫn thuộc làn niêm phong.
- 30 module chưa import được độc lập, theo bốn nhóm: gốc repo cố định (12), đọc asset qua bộ nạp capsule (8), phụ thuộc bootstrap capsule (9), kernel `.so` chỉ cho macOS (1). M1.2 xử lý ba nhóm đầu; nhóm cuối cần build kernel từ `sim/kernel/kernel.c`.
- `LIVE-MAP v0` sai về chuỗi build APK: APK chỉ dùng 18 file của `planning/betaandroid01/native/`.
