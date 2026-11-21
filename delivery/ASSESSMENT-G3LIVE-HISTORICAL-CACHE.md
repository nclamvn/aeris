# G3LIVE: tách thiếu sót lịch sử khỏi tính toàn vẹn runtime

Ngày 08/11/2026. Trạng thái: **đã đánh giá source và khai báo dependency; phương án chưa triển khai, chưa đổi admission hoặc chạy Android**.

## Kết luận và chứng cứ

`research/gcs34/__pycache__/capture.cpython-314.pyc` không phải dependency được khai báo của runtime/build G3LIVE hiện tại. Nó là cache biên dịch của `research/gcs34/capture.py`, công cụ thu thập HTML phục vụ nghiên cứu. Source gốc vẫn khớp fingerprint nghiên cứu. Thiếu cache gây thiếu tính đầy đủ của hồ sơ lịch sử; chưa có chứng cứ rằng nó gây lỗi vận hành bay.

Đã đối chiếu:

- Graph sản phẩm: 7 entrypoint, 239 read input, 100 module input, 320 pin. Không có cache này hoặc source research tương ứng.
- Contract runtime: 181 source pin cộng file pin tự thân thành 182 file; 16 frozen leaf. Contract hiện đạt, không chứa cache.
- 50 candidate manifest hiện diện trong các pool được bảo vệ: các map source/native source/retained/external/product input không khai báo cache hoặc source research này. Đây là kiểm map, không phải chạy lại mọi APK/archive.
- Helper build chỉ dùng Java/shell và công cụ build đã khai báo. Không phụ thuộc công cụ cào research.
- Trong registry protected-manifests, mục cache được đưa vào union bởi `evidence/native79/preservation-before.json`, SHA manifest vẫn đúng. Nó không phải đường dẫn ENDURE.
- QA độc lập đọc source kết luận tương đồng. Không có trace truy cập file trên Android trong lượt đánh giá này; việc chạy thật vẫn phải qua qualification.

## Nguyên nhân đang chặn

`planning/betasimrc01/protect.py` gộp toàn bộ đường dẫn lịch sử thành một kết quả: thiếu bất kỳ file nào thì FAIL. `planning/betasimrc02/g3live/protect.py` kế thừa FAIL này rồi gộp thêm kiểm source/candidate.

Trong khi đó `g3live/root.py` kiểm candidate, nguồn module, graph input thực, execution hold và ngân sách riêng; nó không trực tiếp đọc cache hoặc gọi protect.py. Vì vậy đây là điểm chặn quy trình bảo toàn lịch sử đang áp vào admission, không phải một kiểm freshness/IO đang phát hiện lỗi điều khiển. Không nên sửa physics, tăng deadline hoặc tạo cache giả để chữa điểm chặn này.

## Phương án nhỏ nhất đề xuất

Giữ nguyên checker và mọi manifest lịch sử. Thêm một bộ phân loại chỉ đọc, nằm ngoài source/candidate đang đóng băng, trả ba kết quả riêng:

| Kết quả | Ý nghĩa |
|---|---|
| Historical completeness = INCOMPLETE_KNOWN_GAP | Vẫn thiếu bản gốc; không được báo phục hồi hoàn tất |
| Historical preservation delta = STABLE_KNOWN_GAP_ONLY | Lượt kiểm đầy đủ mới không phát hiện mất/đổi dữ liệu nào ngoài thiếu sót chính xác đã ghi nhận |
| Current execution integrity = PASS/FAIL/NOT_CHECKED | Kiểm nghiêm toàn bộ đầu vào thực thi, candidate/APK/helper/profile và các prerequisite thực tế |

Chỉ cho xét đủ điều kiện đi tiếp khi delta lịch sử đúng một thiếu sót đã chốt và toàn bộ các cổng vận hành hiện có đều đạt. Không biến kết quả preservation cũ thành PASS.

Bản ghi disposition mới, append-only, ràng buộc SHA của policy, manifest gốc, incident/search report, báo cáo full audit mới và candidate mới. Phạm vi đúng một cặp:

- Path: `research/gcs34/__pycache__/capture.cpython-314.pyc`
- Expected SHA256: `b237c2d8bb63f12e8e87f5845e735ddf1df350d2ee581cae2fe470f1ef8c90ed`
- Loại: `HISTORICAL_DERIVED_CACHE_MISSING_UNRESOLVED`
- Chỉ chấp nhận trạng thái thiếu. Nếu file xuất hiện nhưng khác SHA, chặn. Nếu khôi phục đúng SHA, ghi disposition đóng mới và kiểm lại; không sửa bản ghi cũ.

Bộ phân loại phải kiểm report đầy đủ, đúng schema, đúng tập manifest gốc và đúng SHA source checker; không dựa vào mã thoát đơn lẻ hoặc báo cáo cũ. Không bỏ qua lỗi đọc, báo cáo cắt ngắn, manifest thiếu, candidate lỗi hay link target sai. Các khác biệt README/ROADMAP đã ghi nhận trước chỉ được giữ đúng hash baseline đã có, không cấp ngoại lệ mới.

Mọi đường dẫn bảo vệ khác, source/candidate, 11 pool artifact và ENDURE vẫn kiểm đủ byte theo quy trình. Không dùng wildcard `*.pyc`, bỏ cả thư mục research, tự sinh lại manifest hoặc cờ môi trường skip. Nếu graph runtime về sau tham chiếu cache/source research này, disposition hết hiệu lực và phải chặn.

## Các guard không đổi

HostHealth 100 ms; writer/UI 200 ms; freshness 250 ms; speedup 1; cap bù nhịp 500 ms; giữ đủ frame và fsync trước sensor. Giữ guard nguồn, sàn đĩa và dự phòng thao tác; artifact 32 MiB, metadata 100 MiB, export 192 MiB cùng mọi quota/giới hạn actor hiện có. Hồ sơ lịch sử vẫn được tính dung lượng, không được trừ khỏi quota vì phân loại lại.

Không sử dụng ngoại lệ cho journal OPEN, mất producer, registry/TAR, bằng chứng AP reboot, chữ ký/APK hay quyền operator. Không nâng mock thành bằng chứng thiết bị. Candidate code/mock còn execution hold; phương án này không tự tháo hold hoặc coi helper đã qualified.

## Trình tự triển khai và điều kiện bác bỏ

1. Đóng disposition và bộ phân loại cô lập, chỉ tạo báo cáo eligibility; giữ checker bảo toàn cũ nguyên trạng.
2. Mock bằng report đầy đủ và graph thật: đúng gap được phân loại; thêm một file thiếu, thiếu ENDURE, SHA mục khác, manifest đổi, sai link, runtime thêm dependency, sai candidate, lỗi đọc/báo cáo cũ đều chặn. File target có byte sai cũng chặn. Budget PASS riêng lẻ không cấp quyền chạy.
3. Chạy full preservation audit mới. So delta với disposition chính xác; kiểm runtime graph/byte, APK/helper, candidate/profile và admission nguồn/dung lượng/quota theo quy trình. Lưu kết quả lịch sử thiếu tách khỏi kết quả runtime.
4. Chỉ sau các cổng thực đạt mới tạo/cài profile mới, kiểm cold boot/registry/TAR và prerequisite cùng candidate. Kiểm Android–SITL ngắn; chỉ chạy tích hợp 10 phút nếu lượt ngắn đạt. Kết quả ngắn hoặc 10 phút không thay cho ENDURE24h.

Điểm dừng: có bất kỳ thiếu/sai dữ liệu mới hoặc dependency chưa khai báo thì dừng, không mở rộng disposition để ép đạt. Không tuyên bố beta stable chỉ nhờ bỏ điểm chặn cache; phải có bằng chứng nhiệm vụ, video/payload, mất link/reboot và persistence của chính candidate.

## Phạm vi đã thực hiện trong lượt đánh giá

Đã đọc source, map dependency/candidate và kiểm contract hiện tại; chưa sửa admission, chưa thực hiện các mock của bộ phân loại mới, chưa đóng gói/ký, tạo AVD hoặc chạy Android/SITL. Source/candidate đóng băng và lịch sử ENDURE không bị sửa.

Chứng cứ máy và fingerprint: `evidence/betasim-g3-live/cache-runtime-assessment-20261108/assessment01.json`.
Báo cáo full audit sau phục hồi 679 trước đây nằm tại `evidence/betasim-g3-live/recheck-20261108/restore679-post/protected01.stdout`; không dùng nó thay cho kiểm mới trước launch.
