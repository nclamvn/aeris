# Hai cold boot mới và G108

Ngày 04/11/2026. **Hai cold boot đạt; G108 thất bại. Chưa nghiệm thu G1/Beta.** Đây là kết quả runtime thực trên Android emulator, không phải kết quả mock hay bay SITL.

| Cổng | Kết quả | Chứng cứ chính |
|---|---|---|
| Admission | PASS trước từng lượt | Prime đĩa thật 15 giây, nguồn theo policy gốc, metadata/artifact và cổng đạt. Lúc đầu trống 20,72 GiB, pin 97%; không thay ngưỡng. |
| m1601 | PASS | 86,92 giây, SDK0/guardian0, đủ EOF, một graceful stop, không cưỡng bức. Boot 3e3b3443-27d8-407a-a45d-0f16164bd498. |
| m1602 | PASS | 93,40 giây, SDK0/guardian0, đủ EOF, graceful stop. Boot 6d2c1df4-e002-4081-b65b-558fb3eb5866, khác lượt thứ nhất. |
| G108 | FAIL | 116,49 giây, PRODUCT_WRITER_COMMITTED_AFTER200MS_NO_RETRY, trước restart/phiên native thứ hai. Không chạy lại slot. |

Mỗi cold boot có 24 lệnh chỉ đọc và không có request điều khiển. Toàn bộ private TAR 86 file/9 thư mục, byte/mode/UID/GID giữ nguyên so với m1105, SHA256 22d649b6f80a7e8d828a4d1b01d701973924c97e0c9f536480ac4a7d95cfa4b9. Hai lượt có kiểm độc lập rồi Root replay raw/source trước khi cho G108 chạy. Cặp cold boot đạt không thay thế nghiệm thu G108.

Snapshot thử 994f88fa1eeb5e744c42164ef87349a9896a7e6f161523a69b70af18598e3e0c được đóng đúng một lần từ HOLD09 đã qua QA. Vẫn dùng APK development eed4ba7851897af3fb57cd29005a84df41e39a5d97b5ae510baf02321ddc5c17 cũ, không build/ký/cài APK, không đổi SDK/AVD/dependency và không sửa source. Candidate mới dùng 18.845.696 byte trong hợp các pool artifact, dưới trần 20 MiB. Các candidate cũ giữ nguyên byte/mode.

## Điều đã chứng minh trên G108

Chín thao tác điều hướng thực đều giữ nguyên quan sát HTTP gốc và hoàn tất ADB với mã 0; quan sát đến pre-Popen trong 39,222416–76,133458 ms, dưới deadline tuyệt đối 200 ms. Reserve/command credit được chuẩn bị trước quan sát cuối, và bằng chứng gốc vẫn fsync trước gửi. Đây chỉ là số đo của lượt này, chưa chứng minh cải thiện độ trễ tổng quát trên mọi tải host; cũng không phải đo độ trễ phản ứng vật lý của drone.

Journal mới 1bcb1edfaacb4bbab5548294dd591806 đã có STATUS đóng thật, journal header/zero record, đối chiếu nguồn và cold TAR sau force-stop được kiểm. Trạng thái lúc xuất này có 12 generation, 4 journal direct, 8 archived, 0 record và 0 transaction pending. Workspace body/head sequence1 khớp ACK lưu gốc và giữ nguyên trong TAR; không có revision mới, chưa kiểm đọc lại sau phiên restart thứ hai. Journal OPEN cũ 08774b1ad5e0452abbf1f6ebf17c11b2 vẫn đúng byte, không có CLOSE và vẫn chặn archive. Không tự đóng, archive, xóa hay phục hồi quyền.

## Lỗi chặn

Product writer nhận append PROGRESS sequence12 tới reports/companion-progress.jsonl. Đã commit 163 byte, writeSequence637, sau đó guard phát hiện quá 200 ms. Chu kỳ RPC ghi được 369,656917 ms; trong đó bước lock_thread mất 353,884667 ms nhưng CPU thread chỉ 19,458 microsecond. Payload file fsync mất 0,193 ms. Các stage có lồng nhau, không được cộng thời gian stage thành tổng. Record đã commit được giữ nguyên; không retry một append có kết quả bền vững nhưng trễ hạn.

Phần trễ chính đo được ở chờ RLock trong cùng process, không phải bằng chứng fsync chậm. Chưa có identity của chủ khóa nên chưa kết luận thread nào hoặc vì sao giữ khóa. Có lượt inventory của monitor dài khoảng1,34 giây trùng khoảng lỗi. Source snapshot_inventory hiện giữ khóa dùng chung trong lúc quét inventory, nên đây là hướng cần truy vết ưu tiên; trùng thời gian và đọc code chưa thay bằng chứng chủ khóa thực tế.

Sau lỗi, SDK bị disposal cưỡng bức và thoát -6; guardian1. Đây là kết quả đóng bất thường của lượt G108, không được tính normal SDK acceptance và không che bởi hai cold boot đã đạt trước đó. Đủ stdout/stderr/EOF và raw trace được giữ. Chín PID thuộc lượt đã mất, các cổng5582/5583/8895/8896 đóng. Không khởi động AP, không ARM, không bay SITL, không chạy phiên native thứ hai hay lấy cold TAR mới sau disposal. Trạng thái private cuối sau disposal và toàn bộ restart/persistence G1 chưa được nghiệm thu.

## Bảo toàn và bước kế tiếp

Kiểm cuối 11.252 đường dẫn/35 baseline khớp; 159 source,68 file phụ,455 pin và sáu bộ source candidate/APK khớp. Không có file tracked thiếu. Giữ nguyên source/candidate đóng băng, ENDURE, các gói bàn giao và các lần lỗi. Không khẳng định đường dẫn gốc đã hiện diện liên tục trong lịch sử. Không tạo bản sao dự án, cài dependency hoặc thư mục scratch; QA chỉ đọc raw sau khi actor đóng. Chưa commit/push mốc này.

Giữ navigation200 ms, writer200 ms, HostHealth100 ms, freshness250 ms, lossless/fsync, speedup1/cap500 ms và mọi quota/guard gốc. Bước hợp lý tiếp theo là ghi owner/wait/hold của khóa metadata và cô lập quét inventory dài khỏi đường commit, có đối chứng tính đúng/atomic accounting. Mock/fault injection trước, chỉ tạo slot mới sau khi sửa đúng nguyên nhân và các cổng đạt. Không tăng deadline, xóa lock hay retry G108. Lifecycle của journal OPEN vẫn là cổng riêng.

Bằng chứng chính:

- [Cặp cold boot đã replay](../evidence/betarc01/ROOT-UI-DISPATCH09-TWO-SDK-ACCEPTANCE01.json), SHA256 b9610ed6f5280d1b84a838a4ade30a8c34b6477ea06ce6afec9a57f323aa4971.
- [Kiểm độc lập m1601](../evidence/betarc01/qa/UI-DISPATCH09-M1601-COLD01.json), SHA256 1b66d838ce4d31dea171d88338ae440770c0414cbda3fa94d65ab3bda5454ba6.
- [Kiểm độc lập m1602](../evidence/betarc01/qa/UI-DISPATCH09-M1602-COLD01.json), SHA256 d3ec6a3e697035bc62560ca0760028fd9c76d718e8d06e209c0c354639f71b7d.
- [QA G108](../evidence/betarc01/qa/UI-DISPATCH09-G108-COLD01.json.gz), SHA256 100f55d46ca4df1d82f93dd09a068ce45d2eb4fd99c2a81b0b054b9277925d99.
- [Root đối chiếu timing gốc](../evidence/betarc01/qa/ROOT-UI-DISPATCH09-G108-CAUSAL01.json), SHA256 c69b3471f4617702a4b67ece6cee3aec7f05e80efdd73a282a2d3fd41f38bdbb.
- [Toàn vẹn cuối](../evidence/betarc01/qa/ROOT-UI-DISPATCH09-COLD-G108-FINAL-PRESERVATION01.json), SHA256 68d5119f072b4cb0164c831cdec71403a1da80ea4133e7e5572a9d4d5f1c983f.
