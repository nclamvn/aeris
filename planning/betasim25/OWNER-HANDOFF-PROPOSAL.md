# BETA-SIM25: quyết định vòng đời quỹ sau lỗi khởi động

Ngày 11/11/2026. **Đề xuất chưa được áp dụng. Không cấp quyền chạy mới.**

## Điều đã quan sát

Candidate đầu `19493346618306db86024d017840d586c92f48fa50a251181bcbf1b4f687a8f3` qua G0 source/mock và admission, nhưng G1 dừng trước emulator/AP. Guardian đã ghi `NameError:name 'body' is not defined` sau khi `adb start-server` trả exit 0. Hàm khởi động còn trả tham chiếu file thường, trong khi receipt thực nằm trong member pack. Nhánh đóng lỗi của owner lại đòi tham chiếu đóng bình thường, làm hồ sơ owner-terminal chưa lưu được. Đây là lỗi code/hợp đồng, không phải thiếu ổ đĩa hay vượt thời gian 100/200/250 ms.

Raw stderr 3048 byte đã được quan sát, ghi và fsync đầy đủ; SHA256 `d81f84f11c1a1975321269fe6a320244438beb640ce0bcf3c04927a3f6382a63`. Parent terminal ghi FAILED, không có retry. Các tiến trình parent/child/Guardian đã mất. Không emulator, AP hoặc lệnh bay; ADB đã được gọi. Profile chỉ có config và index.

## Vì sao không mở một owner mới độc lập

Ledger gốc tại `evidence/betarc01/m4701/metadata-budget/metadata-ledger.json` còn FAILURE_DRAIN, closed=false và một lease đang treo 36.864 byte. Escrow còn active m4701, completed=0. Không có chứng cứ đóng bình thường để trả lại quỹ.

| Thành phần | Byte |
| --- | ---: |
| Remaining của owner lỗi | 58.339.328 |
| Normal reserve + cleanup reserve + lease đang treo, không trùng remaining | 1.126.400 |
| Emergency closure còn lại của owner lỗi | 995.328 |
| Tổng quyền giữ lại của owner lỗi | 60.461.056 |
| Một owner mới: tổng 14 owner 59.506.688 + closure 1.048.576 | 60.555.264 |
| Cận dưới của hai quỹ độc lập | **121.016.320** |
| Trần metadata hiện hành | **105.906.176** |

Cận dưới đã vượt trần 15.110.144 byte, chưa cộng ledger mới, file hiện có hoặc control mới. Đây không phải admission của bản sửa. Không thể giải bằng đổi tên thư mục, dọn ổ đĩa, thêm namespace hay xóa bằng chứng. Hai cohort chẩn đoán dự phòng không tài trợ một owner độc lập.

## Phương án đề nghị

Cho phép thiết kế **một quỹ xuyên suốt chiến dịch**, có chuyển chủ sở hữu được kiểm chứng sau lỗi. Đây là thay đổi có chủ đích đối với quy tắc hiện đang cấm bàn giao owner lỗi, không phải một lần tăng trần.

1. Giữ nguyên source, candidate, ledger, counter, raw và terminal của lượt lỗi. Không viết lại ledger cũ, không gọi nó CLOSED/PASS và không phục hồi quyền điều khiển.
2. Chứng minh producer cũ đã mất và khóa mọi đường ghi cũ trước khi bàn giao. PID vắng mặt đơn lẻ không đủ: phải nối danh tính tiến trình, source/candidate, terminal gốc, khóa độc quyền và phiên bản registry. Mất điện giữa các bước phải dẫn tới trạng thái từ chối, không hai writer.
3. Giữ lease 36.864 byte trong phần cách ly không được sử dụng. Mang theo mọi chi phí/counter/high-water đã dùng; không khởi tạo lại 14 hạn mức đầy đủ cho bản mới.
4. Receipt bàn giao chỉ được append, ràng buộc SHA ledger/snapshot gốc, nguồn cũ/mới, số dư từng owner và phần cách ly. Bản sửa phải có source/candidate/slot riêng; không chạy lại slot lỗi.
5. Trước actor mới, chứng minh nhu cầu **toàn bộ phần việc còn lại** nằm trong số dư sau chi phí cũ và phần cách ly. Giữ metadata 101 MiB, artifact 40 MiB cùng dự phòng 6 MiB, diagnostic 1608 KiB và toàn bộ hạn 100/200/250 ms, physics/frame/power/disk. Nếu một owner thiếu số dư, dừng; không lấy quỹ khác hoặc tăng trần.
6. Mock gián đoạn tại mọi bước PREPARED/SEALED/COMMITTED, hai writer tranh chấp, source/receiver sai, replay và thiếu original. Chỉ sau proof conservation, khóa ghi và admission thật mới được mở Android. Không tự động retry hay cấp lại quyền bay.

**Chưa chứng minh:** giao thức chuyển quỹ, nhu cầu từng owner sau sửa, ngân sách artifact của candidate tiếp theo và admission của bản mới. Phương án này không bảo đảm mọi lần sửa hoặc lỗi muộn đều còn ngân sách. Không được suy ra đủ quỹ từ việc ổ đĩa còn nhiều dung lượng.

Nếu giữ nguyên quy tắc cấm bàn giao owner lỗi, phạm vi có thể hoàn tất lúc này là bản sửa hai hợp đồng bằng code/mock và bàn giao NOT READY; không có lượt Android–SITL mới hợp lệ.
