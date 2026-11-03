# ADR: một runtime tích hợp và các chặng có bằng chứng

Ngày 03/11/2026. Quyết định được người dùng yêu cầu.

Giữ một nhánh `integration/beta-sim` và một khu vực nguồn đang phát triển `planning/betarc01/active`. Các bản đã giữ/freeze là lịch sử bất biến. Sửa theo bằng chứng trong cùng khu vực nguồn; không tạo cây runtime mới cho từng lỗi. Candidate bất biến vẫn được tạo khi cần để giữ đúng source identity, không tái sử dụng qualification khác candidate.

Phép kiểm tối thiểu đầu tiên kết thúc ở chuẩn bị nhiệm vụ khi chưa ARM: compile, preflight, cấp quyền rõ ràng, upload/readback. Đây có thao tác ghi lên SITL. Guard hiện tại bắt buộc camera/video hợp lệ trước ARM ở ba lớp, vì vậy không gọi đó là chuyến bay không có video và không bỏ guard để tách thử. Các chặng tiếp nối trong cùng case giúp phân loại lỗi mà không tiêu thụ thêm thế hệ native/journal.

H13 thống nhất được điều phối nhưng chưa sửa nguyên nhân G106. Giữ nguyên instrumentation và deadline. Giảm tải/khởi động publisher muộn là điều kiện cô lập chặng sau, không được công bố là bản sửa timeout xảy ra trước Activity.

Mốc beta không đổi: các cổng nhiệm vụ, lỗi/khôi phục và 600 giây tích hợp cùng bản phải được kiểm bằng raw gốc. Phần chưa chạy hoặc lỗi không được chuyển thành PASS nhờ marker hay UI. Phạm vi và tiêu chí thực thi nằm trong TIP-ONE-RUNTIME-BETA.json.

## Nguyên nhân cấu trúc xác định khi rà soát trước chạy

Inventory dùng cùng `mission16.SLOTS` cho quyền thực thi và nhận diện thư mục bằng chứng. H13 thu hẹp SLOTS về các vai trò mới, làm các ca cũ đã bảo toàn không còn được nhận diện ở prelude. Cần tách sổ quyền chạy hữu hạn khỏi sổ sở hữu dữ liệu lịch sử hữu hạn, có nguồn và checksum. Các ca cũ không được chạy lại; byte của chúng vẫn phải được phân loại và tính vào đúng metadata/raw/export/artifact/task domain, tránh tính hai lần cùng inode. Không cho phép glob bỏ qua thư mục lạ hay tăng trần để che sai phân loại. Pure Inventory/admission phải kiểm cây dữ liệu thật trước khi tạo slot hoặc mở SDK.

Lỗi này được phát hiện qua source, chưa gây một lần chạy actual mới. Nó không giải thích timeout G106 đã xảy ra sau admission.

Phạm vi đo được chốt sau đối chiếu: bản cũ bỏ qua các case khác đã khai báo và chỉ tính input lịch sử được chọn; đây là phạm vi cũ cần phân biệt với lỗi dùng chung danh sách. Bản active sẽ mở rộng đo toàn bộ 23 thư mục lịch sử hữu hạn, phân loại đúng domain đã đăng ký (quan sát ban đầu khoảng 8,65 MiB metadata và 9,07 MiB export, chưa tính admission đầy đủ). Các input TAR/bin đã thuộc metadata theo source role cũ vẫn giữ khoản tính đó; sổ inode vật lý chung tránh cộng hai lần vào task peak. Đây là tăng độ bao phủ đo, không giảm quota hay tăng trần. Nếu metadata cộng dự phòng tương lai không còn vừa 100 MiB, phải báo từ chối thực và không chạy SDK.

## Quyết định cuối về scope trước HOLD và trước actual

Đối chiếu độc lập mã gốc xác nhận mỗi slot có Campaign, clock, evidenceRoot và 14 owner riêng; Inventory trước đây cố ý bỏ qua các case khác đã khai báo. Vì vậy phương án tính toàn bộ metadata/export lịch sử vào quota case hiện tại là tăng scope, không cần để sửa nguyên nhân dùng chung danh sách. Phương án tăng scope ở đoạn trước được giữ làm lịch sử xem xét, không áp dụng. Quyết định cuối tại ACTIVE-ACCOUNTING-SCOPE-DECISION.json: giữ nguyên domain quota gốc, các input lịch sử được chọn vẫn chịu khoản tính gốc; giữ union artifact toàn bộ pool. Phân loại và công bố riêng toàn bộ dữ liệu lịch sử read-only bằng sổ namespace có pin, không mở quyền thực thi. Dữ liệu lưu lại vẫn làm giảm df thực tế và được guard floor/forecast gốc kiểm. Không thêm guard quota vĩnh viễn trên toàn lịch sử, không bớt guard hiện có. Preview tăng scope trước đó chỉ là phép tính giả thuyết, chưa chạy actual.

## Ranh giới chẩn đoán và quyền điều khiển

Các checkpoint/đo check mới phục vụ quy nguyên nhân và đối chiếu lịch sử, không tự tạo quyền ARM hay thay cổng beta. Giữ nguyên toàn bộ live preflight/video/clock/RootWire và oracle raw G2/G3/G4 gốc. Prefix có thể được xác nhận trên một cut đã commit với clock của cut; nếu chỉ quan sát chẩn đoán chưa đủ thì ghi UNKNOWN/NOT_CHECKED và giữ ref, không gán PASS hoặc tạo yêu cầu pipeline toàn cục phải idle. Lỗi gốc của writer/guard/source-integrity vẫn được truyền và đóng lỗi bình thường; không bắt rộng để che lỗi thật. Lỗi triển khai driver/thứ tự phase phải được phân loại đúng là harness, không gọi là drone vật lý lỗi.
