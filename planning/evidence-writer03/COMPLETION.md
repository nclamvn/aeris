# EVIDENCE-WRITER03

Trạng thái: PASS_CODE_AND_TWO_PROCESS_MOCK. Chưa niêm phong candidate, chưa nghiệm thu Android–SITL hay beta ổn định.

Đã sửa nguyên nhân xung đột pack: Guardian giữ một writer claim theo PID, lease, source và instance. Root chỉ đọc launch đã commit; truy vấn ps của Root được ghi lossless vào host_queries. Chỉ định guardian/companion xảy ra trước spawn, không cho companion hay instance khác tiếp quản. Ghi logical, ghi vật lý và seal đều kiểm cùng claim; không reattach encoder sau lỗi.

Đường đóng lỗi dùng receipt đã được dự trù trước spawn từ regular command_receipts trong cùng lease. Quỹ receipt khẩn cấp bằng 0 vẫn đóng được receipt. Lỗi giữ lease, không hoàn tiền, không phục hồi quyền và không nâng failed close thành normal acceptance. Capture chưa khởi tạo được ghi là không đầy đủ; IO không rõ kết quả giữ trạng thái bất định và không tự retry.

## Verify

15/15 ca đạt yêu cầu đã khai báo. Đây gồm cả ca phải từ chối hoặc tái hiện lỗi, không phải 15 nhiệm vụ bay thành công.

| Ca | Kết quả cần đạt | Verify |
| --- | --- | --- |
| baseline | Mã R2 tái hiện MEMBER_NO_REATTACH_OR_UNCERTAIN_REUSE với hai PID | PASS |
| happy | Root đọc launch/ps, Guardian seal, child exit 0, pipe EOF đầy đủ | PASS |
| failed-close | Receipt có SHA khi emergency receipt còn 0, giữ lease lỗi | PASS |
| root-logical | Root ghi logical member bị từ chối, pack không đổi | PASS |
| root-physical | Root ghi trực tiếp pack bị từ chối | PASS |
| duplicate-instance | Cùng PID nhưng budget instance mới không tiếp quản | PASS |
| query-failed | Guardian đã thoát: ps lỗi, lưu prefix/exit, không cấp trust | PASS |
| unknown-io | Receipt IO bất định giữ lease và không retry | PASS |
| underfunded | Thiếu reservation receipt: không spawn | PASS |
| capture-init-failed | Lỗi dựng capture: receipt giữ đúng captureComplete=false | PASS |
| producer-killed | SIGKILL producer: exit -9, giữ prefix/receipt và lease | PASS |
| concurrent | Root query trong lúc Guardian append: đọc đúng prefix và SHA | PASS |
| foreign-companion | Child vai trò companion không chiếm writer | PASS |
| early-claim | Child đến trước PID bind: chỉ claim sau enrollment | PASS |
| two-clients | Bootstrap/create_case có hai ps riêng; lượt thứ ba từ chối | PASS |

Bằng chứng: verify.json, mock-evidence/*/manifest.json và integrity.json. Chạy bằng Python process, pipes, ps, flock, fsync và encoder/reader thật; SDK/emulator/flight actor được giả lập. Source identity và namespace được ánh xạ rõ cho mock. Không đo hay chứng nhận hiệu năng Android, IPC HostHealth hoặc chuyến bay từ các ca này.

## Ngân sách và bảo toàn

Không tăng bất kỳ trần nào. Query Root giữ 32 KiB trong host_queries 1 MiB trước capture; tối đa hai record mỗi role, cận allocated 20 KiB/role. Mỗi diagnostic child giữ 16 KiB trong command_receipts 5 MiB trước spawn, tối đa bốn child theo counter cũ. Không tạo thêm child lease riêng cho receipt; không lấy tín dụng từ lease lịch sử, emergency reserve hay dự đoán nén. budget.json ghi rõ cận và phạm vi; admission toàn campaign mới chưa được kiểm.

Kiểm lại 13.583/13.583 file bảo vệ: không thiếu, không đổi SHA/mode/size. Ba capsule của mốc trước và tám log supervisor gốc khớp SHA đã ghi. ENDURE không sửa. Các hằng top-level của module cũ giữ nguyên, gồm trần metadata 101 MiB và các pool; không sửa guard 100/200 ms, input freshness 250 ms, speedup/cap hoặc chính sách frame/fsync.

Namespace .ew03-* tự dọn sau mock; không copy dự án, không dùng /tmp, không cài dependency, không tạo AVD, ký APK hay chạy SITL. Không commit/push trong tác vụ này.

Bước tiếp có thể kiểm được: đóng một candidate ZIP mới từ source đã kiểm, xác minh manifest/pins và closed contract của toàn pipeline, tính admission đầy đủ trước slot/actor. Không tái sử dụng quyền m5401 hay gọi các kết quả mock này là runtime READY.
