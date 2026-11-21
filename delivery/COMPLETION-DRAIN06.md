# DRAIN06: tách đóng bình thường và khẩn cấp

09/11/2026. **Đã hoàn tất source/mock và chuẩn bị đóng gói. Android–SITL chưa chạy vì admission metadata chưa đạt.** Không nghiệm thu beta hoặc cập nhật ứng dụng đang chạy từ kết quả này.

## Kiến trúc đã triển khai

MetadataBudget nay có các pha `LIVE`, `NORMAL_DRAIN`, `FAILURE_DRAIN`, `CLOSED`.

Chỉ Root được cấp quyền đóng bình thường, sau khi input đã bị thu hồi và writer gốc đã hết frame/inflight. Quyền gắn với nguồn, candidate, slot, PID/PPID và các child lease do Root sở hữu. Guardian được ghi dữ liệu đóng theo phạm vi đã đăng ký, không được tự cấp quyền. Actor mới bị chặn sau khi thu hồi ingress.

Ghi đóng bình thường giữ nguyên owner/path/giới hạn nội dung logic trước khi chọn pool tính phí. Guardian, monitor, stream và receipt dùng các owner vận hành hiện có. Năm đường diagnostic đóng cố định (IPC client/server, disk attribution, writer trace, terminal) tính vào pool lifecycle 8 MiB. Không mở miền đường dẫn tùy ý hay phân loại raw/export/artifact thành metadata.

Phần quota đóng bình thường được dành trước từ các owner hiện có trước actor. Nó có các giới hạn logic tương ứng, được tính đúng một lần trong tổng ngân sách; dữ liệu đang chạy không được tiêu phần dành này. Nhóm query dừng SDK được bảo vệ riêng 65.536 byte (64 KiB) từ pool Guardian 3 MiB qua `cleanup_operation`, không lấy từ quỹ khẩn cấp. Query, guest sync và output đóng vẫn giữ các giới hạn gốc.

Khi có lỗi, quyền normal drain bị thu hồi trong khóa ngân sách trước khi lỗi được truyền ra ngoài. Ghi tiếp theo dùng đúng CLOSURE/CLOSING_OWNERS; không nạp lại quota, mượn pool, fallback thành công hoặc trả lại byte đã dùng. Phần dự phòng normal chưa dùng chỉ được trả về đúng owner sau normal finalize hợp lệ, không áp dụng cho lượt lỗi. Normal quota không đủ thì từ chối trước actor hoặc kết thúc lỗi, không dùng quỹ khẩn cấp để giả hoàn tất.

SDK exit 0 không tự đóng ledger hoặc chuyển escrow. Finalize vẫn cần case/native/input, managed SDK–Guardian exit 0, durable drain, không lease/inflight/lỗi và các proof gốc. Nếu lỗi sau khi local đã CLOSED, giữ nguyên ledger/terminal; diagnostic ghi bên ngoài phạm vi đã đóng, phân biệt global commit đã xác minh, còn active hoặc chưa rõ. Không suy ra “chưa commit” chỉ từ một exception.

Đã ghép vào các đường đóng của Workbench, Guardian, Monitor, OnceStore/ACK, trace/disk/IPC, native, power worker, guest sync và các ranh giới G3. Thành phần đóng trong lúc nhiệm vụ còn LIVE dùng đường normal component; không thu hồi toàn cục sớm khi SAF delivery vẫn cần chạy. Lần flush đã durable được kiểm đọc lại, không gọi flush lần hai hoặc ghi đè khi xử lý lỗi.

## Kiểm chứng

Runtime hữu hạn 182 file, 27 thay đổi so với candidate gốc `730bef54185cae767769f4fc02980547224ac4f706f85261e9623e9be77ce177`. Graph giữ 324 pin, 243 read input; writer contract 308 site, 14 owner. Bộ đọc thật kiểm đủ 8 input; không dùng mock để thay kết quả đọc nguồn.

| Bộ kiểm | Kết quả và phạm vi |
|---|---|
| Core | 18 kiểm; Budget/Escrow thật chạy 21 role nối tiếp trong mô hình metadata, giữ nguyên quỹ khẩn cấp |
| Caller | 9 kiểm; các method Workbench/Writer/Monitor/OnceStore và finalize/commit chạy thật, biên OS và proof lookup được khai báo là fixture |
| Entry + cold adapter | 25 kiểm; routing/source/reader và cài nguội không tạo Activity permit |
| Contractor kết hợp | 52 kiểm, exit 0, 3,094 giây; chạy lại không tính thành test mới |
| QA độc lập | 8 kiểm bổ sung trực tiếp caller/SDK/input; báo cáo QA 35 kiểm gồm 27 kiểm core/caller chạy lại và 8 kiểm này |

Các ca quan trọng đã đạt: caller sai PID/PPID/nguồn/slot, writer còn việc, thu hồi khi lỗi, tranh chấp ghi normal–failure, quota không đủ, fsync lỗi, lỗi sau SDK stop, lỗi trước/sau global commit, giữ byte đã flush. Luồng `request_stop → cleanup_operation → capture_command/ensure` dùng pipe OS giả nhưng các hàm thật, vẫn chạy được khi phần Guardian đang dùng bằng 0 và phần đóng đã được cấp đủ. Lỗi query thứ ba thu hồi quyền trước khi gửi kill; ACK không được coi là SDK exit.

Trường hợp `adb root` exit 1 do transport không chắc chắn vẫn giữ lỗi gốc, chỉ đọc wait/UID 0/cùng boot theo classifier hiện có; không gửi lại root và không tự cấp quyền.

Mô hình 21 role là kiểm ownership/ngân sách đóng, **không phải 21 chuyến bay**. Chưa chạy vòng OS thực của Guardian, sampler live, native UI hoặc corpus deep G3/private frame trên bản mới. Ranh giới G3 chỉ dùng witness quiescence hữu hạn trước SDK stop; các kiểm raw/AJ02/native sâu sau SDK vẫn giữ nguyên và chưa được chứng minh bằng phiên Android–SITL mới.

Một lỗi chuẩn bị được phát hiện bằng admission thật dù mock entry đã xanh: helper dẫn xuất mong tên schema mới cho seal lịch sử cũ. Đã sửa đúng expectation về schema gốc, không sửa seal hoặc lịch sử; sau đó sinh lại toàn bộ graph/pins và kiểm lại 52 ca, reader và seal thật.

## Admission và đóng gói

Mọi giá trị CAP, CLOSURE, CLOSING_OWNERS, 14 OWNERS, counters, floor, 100/200/250 ms và guard physics/frame/fsync được đối chiếu không đổi với nguồn gốc. Artifact 40 MiB, dự phòng phiên bản 6 MiB và metadata 100 MiB giữ nguyên.

Snapshot admission cuối:

| Thành phần metadata | Byte |
|---|---:|
| Dữ liệu hiện tại được tính đủ | 40.271.872 |
| Envelope tương lai dùng chung | 64.356.352 |
| Dự phòng diagnostic còn lại | 573.440 |
| Tổng dự toán | 105.201.664 |
| Trần | 104.857.600 |
| Vượt | **344.064 byte = 336 KiB** |

Đây là từ chối dự toán ngân sách cả chiến dịch, không phải metadata thực đã dùng hết 100 MiB. Trường `metadataInventoryFailure=null`: đọc/kiểm schema hợp lệ, từ chối là số học đúng của guard. Đĩa còn khoảng 49 GiB và đạt ngân sách đĩa; artifact hiện tại cùng dự phòng cũng đạt.

Preview đóng gói thật với seal QA đã kiểm source/native/graph. Artifact dự kiến 29.372.416 byte, cộng dự phòng 6.291.456 thành 35.663.872 byte, dưới 41.943.040 byte. Đây là preview không ghi: **chưa tạo candidate** có SHA dự kiến `8aecdd00648631eab04f782a2d347de93ba88435fe3f29434c0cf22db0c854ae`. Label preview là code/mock hold, không cấp execution authority.

Do admission metadata false, không tạo profile, slot m31/r7, emulator, APK hoặc campaign mới; không chạy SDK/G1/SITL/10 phút. Không giảm dự phòng, loại hồ sơ cũ khỏi quota, đổi phạm vi kiểm để vừa trần hoặc tự nâng 100 MiB.

## Bảo toàn và hồ sơ

Đối chiếu 605 file nguồn cũ và 209 file thuộc năm slot giữ lại: không đổi SHA/membership. m3001 giữ nguyên chứng cứ cài nguội đã đóng hợp lệ; m3002 vẫn là lượt owner lỗi, escrow còn active, không hoàn quota hoặc lấy làm credit cho bản mới. Các cây diagnostic lịch sử đã seal không đổi. Không sửa source/candidate cũ hoặc ENDURE.

Checker lịch sử thật cuối vẫn `INCOMPLETE_KNOWN_GAP` / `STABLE_KNOWN_GAP_ONLY`: một cache thiếu và hai khác biệt tài liệu đã biết, không có delta mới. Checker gốc vẫn FAIL; source integrity của frozen base lịch sử không thay qualification của runtime mới. Không tuyên bố đường dẫn đã hiện diện liên tục.

Hồ sơ chính:

- `planning/betasimrc02/g3drain/TIP-ADR.md`, `derive.py`, `overlay-inputs01.json`, `derivation01.json`: thiết kế và bộ dẫn xuất tái lập.
- `planning/betasimrc02/g3drain/runtime/source/aeris_runtime/`: source hoàn chỉnh, không chỉnh bản cũ.
- `evidence/betasim-g3-life/drain06/qa/packaging-gate01.json`: seal packaging-only, SHA256 `ba23c7a69f7099a4eb628fe9a16ff00ea278950b3fbe7b3601f4a8a0bd354862`.
- `drain06/qa/verification01.json`: QA độc lập, SHA256 `4d8edc30168c5c202310af711c1ab16cdb0938e3b5d1bd6510bc5d5669a7e84a`.
- `drain06/contractor-final-mock01.json` và stdout/stderr gốc: tập 52 kiểm cuối.
- `drain06/packaging-preview01.json`: định danh và dự toán candidate chưa tạo, SHA256 `025d7fc8906cee62661c9b95cc9d377a7b4dc6d90729cfdbe7d0780639392913`.
- `drain06/final-verification01.json`: fingerprint, guard, bảo toàn và admission cuối, SHA256 `eefac918578dbd201227441f18ce95628e757424a49111e60ebfd814f82b880a`.
- `drain06/history-434665097204875/result.json`: kiểm lịch sử cuối, SHA256 `43a856060f9da00db6e5f31516bac7b7e776b76e7e0e22b235ef80dd97846ba8`.

Đã dọn các fixture mock tạm và helper chuẩn bị `planning/betasimrc02/g3drain/prepare_callers.py` do task tạo. Giữ bộ tái lập cuối, mọi receipt và bằng chứng. Không tạo bản sao toàn dự án, cài dependency, build Docker, build/ký APK hoặc commit/push.

**Kết luận: READY trong phạm vi source/mock của cơ chế đóng mới; NOT READY cho thực thi Android–SITL hoặc beta. Cổng còn chặn là ngân sách dự toán metadata, không phải lỗi normal/emergency đã tái hiện ở m3002.**
