# G3LIVE: helper đã build, bộ chuẩn bị đã kiểm

Ngày 07/11/2026. **Hoàn tất trong phạm vi anh đã chọn: helper và chuẩn bị. Chưa nghiệm thu Android.**

Helper đã được biên dịch thật bằng công cụ Android/JDK có sẵn trên máy, đúng một lượt. Javac và D8 đều exit0. Không tải hoặc cài dependency. Gói JAR chứa duy nhất classes.dex039; kiểm CRC ZIP, header, SHA1/Adler32 và lớp/method liên quan đạt. Kiểm này không thay thế việc thực thi trên Android.

| Hạng mục | Kết quả |
|---|---|
| Helper Java → DEX/JAR | Đạt, có log gốc đầy đủ |
| Source holding và phân loại artifact | Đạt:182 file runtime,320 pin; JAR/receipt là artifact mới có tính quota |
| Namespace và profile creator cô lập | Đạt code/mock, không tự gọi tạo profile |
| Bộ kiểm đầy đủ trước bổ sung profile creator |260 kiểm đạt |
| Kiểm liên quan sau bổ sung profile |16 kiểm đạt, gồm5 kiểm mới; không cộng trùng thành 276 |
| QA tách vai | Helper6/6, namespace13/13, profile5/5 đạt; không còn P1 trong phạm vi kiểm |
| Journal OPEN trên emulator | NOT_CHECKED, hoãn theo lựa chọn của anh |
| AP reboot và quan sát boot mới | NOT_CHECKED |
| Android–SITL ngắn | NOT_CHECKED |

Helper: `planning/betasimrc02/g3live/native/native-g3.jar` (23.336 byte).
SHA256: `3e2c27a30eff7d8b0dc544cd7f21b922bddeef6c9e3ee94ad7d4f91f026c739b`.
Receipt: `planning/betasimrc02/g3live/native/helper-build.json`.
Checksum: `evidence/betasim-g3-live/helper.sha256`; từ gốc repo có thể dùng `shasum -a256 -c evidence/betasim-g3-live/helper.sha256`.

Toàn bộ công việc ở `planning/betasimrc02/g3live`. 210 file G3 cũ giữ đúng SHA. Đối chiếu 68.626 đường dẫn bảo vệ không phát hiện thiếu hoặc sai lệch mới; source/candidate cũ và ENDURE giữ nguyên. Hai khác biệt README/ROADMAP có từ trước được công khai trong bản kiểm. Không tạo candidate, AVD, profile, APK, chữ ký hoặc chạy Android/ADB/SITL. Thư mục biên dịch/kiểm tạm đã dọn. Chỉ giữ bản nguồn dẫn xuất nhỏ, không sao chép cả dự án hay dùng thư mục tạm ngoài repo.

Artifact thực tăng 28.672 byte, từ 25.923.584 lên 25.952.256 byte, dưới trần 32 MiB. JAR và receipt là hardlink tới đúng object SHA trong CAS, không được coi là dữ liệu cũ miễn quota. Binary và receipt máy này được giữ tại host theo chính sách repo. Giữ mọi guard 100/200/250 ms, speedup 1, catch-up 500 ms, đủ frame, fsync trước sensor, metadata 100 MiB, export 192 MiB, sàn 10 GiB cùng dự phòng và các giới hạn khác.

Lưu ý chứng cứ: receipt bên trong giữ SHA android.jar, d8 script và javac; trace bên ngoài ràng buộc thêm Java/d8.jar, argv và log gốc, được QA đóng fingerprint riêng. Javac có một cảnh báo về system module path, D8 sạch stderr. Không chạy build lặp để đo tính tái lập byte. Không suy ra khóa Android, hiệu năng hoặc tương thích API thực từ build thành công.

Khi anh cho phép quay lại runtime, cần admission thực tế và các cổng cùng-candidate: fresh genesis, SDK/native và nhiệm vụ ngắn trước các kiểm G3. Không dùng 16 fixture tiền nhiệm trong mock làm nghiệm thu thật, không bỏ execution hold hay ghi đè profile cũ để đi tắt. Admission toàn chiến dịch hiện vẫn từ chối dung lượng; lượt này kết thúc ở bộ chuẩn bị theo chỉ định của anh.

Hồ sơ đầy đủ: `evidence/betasim-g3-live/completion01.json`, `source-gate03.json`, `final-readback01.json`, `helper-build01-result.json`, `qa/FINAL-REVIEW02.md`. Các bản kiểm cũ, lỗi kiểm QA và bản superseded vẫn được giữ nguyên.
