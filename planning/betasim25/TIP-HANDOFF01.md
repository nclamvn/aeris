# BETA-SIM25 / HANDOFF01

11/11/2026. Người dùng đã quyết định: “Cho phép triển khai bàn giao quỹ có kiểm chứng”, theo OWNER-HANDOFF-PROPOSAL.md. Quyền này cho phép thay riêng vòng đời chuyển owner sau lỗi, không tăng trần, không reset counter, không đóng bình thường lượt lỗi và không phục hồi quyền điều khiển. Contractor thiết kế/kiểm; Builder triển khai một bộ cô lập; QA phản biện độc lập.

## Phạm vi hữu hạn

Chỉ hỗ trợ predecessor thực tế: candidate19493346618306db86024d017840d586c92f48fa50a251181bcbf1b4f687a8f3, slot m4701, lỗi Guardian trước endpoint/emulator/Activity/AP. Giữ nguyên source/C0/ledger/escrow/profile config/raw/terminal của lượt này và mọi nguồn cũ/ENDURE. Không mở API phục hồi chung cho lỗi sau bay, journal Android mất producer hoặc mọi slot bất kỳ. Bất kỳ trường hợp khác phải từ chối.

Đích là một runtime repair01, một C0 và profile mới qua generator29b; dự kiến m4801–m4808/r860–r872 phải kiểm chưa sử dụng. Ghép hai sửa hợp đồng ADB packed-reference và failure-only owner-terminal đã kiểm. Không thay APK6ead...20f, không build/ký mới. Một đợt sửa QA tổng hợp trước seal; không sửa source sau seal và không tự chạy lại slot lỗi.

## Một quỹ, đủ phương trình

Từ ledger gốc đã giữ: 14 owner có tổng59.506.688 = general58.339.328 + normal tags1.024.000 + cleanup tags65.536 + pending cách ly36.864 + đã dùng40.960. Emergency1.048.576 = còn995.328 + đã dùng53.248. Các closingOwners/normalLogicalRemaining là hạn mức con, không là tiền bổ sung.

Không cấp lại OWNERS hoặc closure đầy đủ. Cùng mục đích mới được kế thừa normal/cleanup tags; không nhập chúng vào general rồi dự phòng lần nữa. Guardian general2.932.736 + normal139.264 + cleanup65.536, so nhu cầu gross3.133.440, còn4.096. Tương đương general cần2.928.640 cùng tagged204.800. Campaign còn1.036.288 so978.944. External_task còn991.232;36.864 không được sử dụng. Số này là kiểm năng lực, chưa là chứng minh workload hoặc admission.

Phải chứng minh từng owner, emergency tail và toàn phần việc21 bước còn lại. Duy trì chi phí thất bại8 KiB Guardian và12 KiB campaign; case mới có profile64 KiB không xóa8 KiB đã dùng. Không ghép pack reference cũ vào context mới. Counter cục bộ được gắn logical role: sửa lại fresh-install phải mang counts của fresh-install lỗi, còn bước kế tiếp chỉ qua chuyển normal đã có. Cumulative costs/high-water/counter/failureRecords không giảm hoặc bị quên.

Giữ metadata101 MiB, artifact40 MiB cùng dự phòng6 MiB, diagnostic1608 KiB,100/200/250 ms, sàn10 GiB, nguồn, exit0, speedup1/cap500 ms/đủ frame/fsync trước sensor. Diagnostic giữ114 original tại chỗ1312 KiB, cộng148 KiB bản sửa và148 KiB dự phòng cuối. Tổng ba cohort kể cả lượt lỗi, không mở pool mới. Không coi quỹ chẩn đoán là quyền chạy hoặc quyền hoàn quỹ metadata.

## Fencing và hợp đồng dữ liệu

1. Snapshot/hash nguồn, local ledger, active escrow, pending lease, raw/control/terminal và các launch/close/consume original. Ràng buộc PID/start/source/C0; không coi PID vắng mặt đơn lẻ là khóa ghi.
2. Giữ khóa độc quyền trên đúng inode lock của ledger và escrow cũ trong suốt khi có writer mới được phép. Không O_CREAT/chmod/đổi old lock. Old code không đọc registry mới, nên certificate đơn thuần không đủ. Fence supervisor chết/khóa mất/đổi inode thì writer mới phải dừng trước ghi; không tự resume.
3. Registry phiên bản append-only tại root reports đã được Inventory tính đủ. PREPARED/SEALED/COMMITTED riêng, no-replace và fsync; có số dư từng owner, tag, phần cách ly, SHA predecessor và nguồn/C0/slot mới. Kiểm source-bound head dưới lock; tối đa một successor. Không thêm file tùy ý vào escrow cũ.
4. MetadataBudget của successor chỉ nhận capability được tạo sau kiểm chứng thực tế và bound vào writer/fence identity hiện tại. Không nhận một dict chứa admitted=true. Ledger mới mang lineage/cost/holds/high-water/counter rõ; old leaseActors chỉ là historical quarantine, không được enroll PID mới.
5. Resource model/Inventory charge toàn bộ file cũ và mới, giữ pending nghĩa nguyên vẹn, tính một funding lineage. Phân biệt old unpublished future writer được khóa vĩnh viễn với old original đã publish. Không dùng nhãn để trừ file, không gọi failed ledger LIVE/CLOSED và không cấp lại quỹ đầy đủ.
6. Mỗi ingress/claim/write/normal commit kiểm epoch hiện tại; old C0/slot không được hồi sinh. Restart/reacquire chỉ tạo proof mới sau revalidation, không lấy receipt cũ làm quyền hiện tại. Cả chuyển bình thường giữa21 role và đóng lỗi phải giữ phương trình.

Tận dụng metadata_campaign, resource_model, metadata_budget, startup_budget/storage_profile, Inventory và control publication đang có. Tránh thêm framework riêng; mọi writer mới có site/owner và future obligation hữu hạn. Registry/certificate không lấy từ Guardian4-KiB margin; phải có claim riêng trong phần metadata chung còn lại, trước actor.

## G0 và điểm dừng

Mock qua API thật: producer sai/PID reuse, hai contender, đổi ledger/counter/ref/source/slot, stale head/capability, khóa mất, supervisor chết, gián đoạn từng write/fsync/commit/activation, trường hợp source/OS lỗi và snapshot thiếu. Không stub claim/admission trả PASS. Fixture OS/funding DATA phải được ghi rõ và không cấp actor authority.

Chứng minh đúng gross/net vector, quarantine, normal/cleanup tags, emergency tail với reserve bị giảm, file growth/counter cùng cut; replay sau restart bảo toàn byte/không hai writer. Đồng thời chạy actual startup control flow bằng OS boundary giả và packed receipt/ref roundtrip. Giữ file owner-terminal trong4 KiB: failure nhỏ dùng JSON/locator như cũ; failure lớn được giữ toàn bộ canonical value một lần trong một entry bất biến của ledger cùng case/source/C0, rồi terminal chỉ giữ locator, số byte, SHA và các cờ failure-only. Đây là thay biểu diễn, không bỏ nội dung. Reader phải khôi phục nguyên byte và kiểm Guardian prefix; normal output không đổi. Phải dự toán entry hữu hạn này trong guard ledger64 KiB và pending128 KiB trước actor, không suy ra từ ledger hiện tại17 KiB. Không overwrite/retry entry, không cập nhật source/C0 cũ. Nếu không đủ chỗ hoặc kết quả ghi chưa rõ: từ chối/INCOMPLETE, không giả complete. Không tăng cap, giả tỷ lệ nén hoặc truncate thêm nội dung để PASS.

Chỉ khi tất cả trên đạt mới seal, preview artifact, kiểm source/candidate/profile thật và admission. Chỉ mở G1/cold boot; lượt ngắn phải đạt rồi mới600 giây. Bất kỳ balance thiếu, proof chưa có, pending không xác định hoặc guard không đạt: không actor, giữ bằng chứng và báo NOT READY. Không tự suy ra khả năng chạy từ tổng tiền hoặc disk free. Handoff này không được dùng làm chứng cứ bay hay đóng bình thường của predecessor.

## Làm rõ ngày 11/11: quyền ghi và bằng chứng khả năng

EOF hoặc FAILURE_DRAIN chặn ngay mọi productive ingress, dispatch, claim và cấp quyền mới. Riêng operation đã được cấp quỹ trước khi đọc được phép hoàn tất ghi/fsync/receipt cho đúng byte đã đọc, dưới cùng token/source/PID/path và khóa fence còn giữ. Đây là data drain hữu hạn, không là khôi phục LIVE, hoàn quỹ hoặc quyền phát lệnh. Token cũ đang cách ly36.864 byte không thuộc đường này. Khoản giữ phải bao trùm read → durable publish → receipt → release; không được trả lease trước rồi đẩy prefix131.073 byte vào emergency commands32 KiB. Dùng mô hình held-producer hiện có, không API drain nhận dict tùy ý. Sai token, drift, vượt bound hoặc IO chưa rõ phải giữ reservation và công bố INCOMPLETE, không retry hoặc giả complete.

Chứng minh trước actor gồm conservation, không cấp hai writer, cut toàn vòng đời nằm trong các trần, bound của từng publication/phase và xử lý mất/quá quỹ đúng cách. Không giả định tổng mọi file ceiling độc lập đều xuất hiện cùng lúc; phải có call graph hoặc test fault cho correlation đã dùng. Capacity/admission không chứng nhận mọi workload tương lai hoàn tất bình thường. Đường danh định21 bước và600 giây vẫn phải đo thật sau các gate; normalWorkloadQualified=false cho đến khi có dữ liệu. Không hạ tiêu chí full-frame/fsync/deadline hay dùng INCOMPLETE để nghiệm thu gate.

Quỹ emergency giữ995.328 byte và đúng subcap đã hao. Nhiệm vụ trước seal: xử lý prefix bằng lease trước đọc; bound lại failure terminal bằng canonical ledger entry; lập bảng phase-tail của các call site thực. Rich diagnostics chỉ được lưu từ phần đã tài trợ; nếu không chứng minh đủ thì báo thiếu chứng cứ, không tăng trần hoặc lấy quỹ mục đích khác. Hai quỹ độc lập vẫn bị cấm.

## Quyết định biểu diễn ledger trước seal

Cho phép thử factoring lossless của đường dẫn fileHighWater trong bản repair01, không sửa ledger cũ. Trần file ledger thực lưu vẫn64 KiB, bản hiện tại+còn pending vẫn128 KiB; không tăng metadata hoặc hoàn tiền. Biểu diễn vật lý mới phải có format/version riêng, canonical JSON, số byte và SHA của toàn bộ state ngữ nghĩa; đọc v3 cũ vẫn được kiểm, ngữ nghĩa owner/counter/path/high-water không được mất hay đổi. Semantic expansion phải có bound hữu hạn riêng trong RAM; không lấy semantic checksum làm writer authority. Mọi cold reader hiện đọc JSON trực tiếp phải dùng chung decoder đã kiểm, không chỉ sửa _save.

Factoring không tự chứng minh workload: projection290 proof rows vẫn quá64 KiB. Phạm vi nghiệm thu là21 role và các nhánh gián đoạn đã khai báo, cần count từ call graph thật, không tự hạ trần128 incident chung thành50. Projection thử50 row + terminal đầy đủ52.500 byte chỉ là DATA và còn thiếu typed future fields. Nếu kịch bản được khai báo vượt khả năng vật lý, phải chặn trước actor; không gọi kết quả đó READY. Growth khác chỉ được nhận khi còn headroom đã giữ cho terminal, trước dispatch/read cần lưu. Những giới hạn này không thay thế kiểm Android hoặc đo600 giây.

**Quyết định sau kiểm call graph thực:** cả21 role được DriverLoader chọn đi qua WorkbenchRuntime, không qua legacy Supervisor/Lifecycle/BudgetFileIO. Vì thế không có lifecycle-proof HighWater row mới trên đường này. Projection17+128 incidents thuộc đường legacy, không phải block của beta hiện tại. Không ghép codec vào repair01; giữ vật lý ledger v3 và mọi cold reader. Codec chỉ là thử nghiệm nguồn chưa tích hợp. Projection v3 với đầy đủ terminal reserve hiện48.726 byte, còn16.810 byte cho các field thực mới, vẫn cần bound hoàn chỉnh. Không đặt cap50 tùy ý, không gọi số này admission.
