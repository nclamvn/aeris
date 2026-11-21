# Đọc bản ghi khởi động Guardian từ gói bằng chứng

Bản vá áp dụng vào `aeris_runtime/host_health.py` trên mã nguồn kế tiếp. Preimage là SHA-256 `32467df2f4c3dbe549bb754987a793153f9678568550381c7fde07600c02d856` của candidate R2. `git apply --check` đã đạt trên nguồn R2.

`GuardianClient` chọn định dạng theo release plan. Với slot dùng gói, client đọc tham chiếu `launch.json` đã commit từ ledger của đúng case, đối chiếu nguồn, vai trò và giới hạn kích thước rồi xác minh prefix và member đã niêm phong trong `normal-evidence.pack`. Phần kiểm SHA của mã nguồn, PID, thời điểm tiến trình bắt đầu, ngân sách và socket vẫn chạy sau bước đọc. Slot cũ dùng tệp riêng theo kế hoạch của nó.

Replay chỉ đọc ledger và gói gốc `m4901`. Bản R2 cũ tái hiện `FileNotFoundError`. Bản vá đọc thành công member 1.249 byte từ đúng prefix 7.231 byte, SHA-256 member `3003e8aa5eeb75e8f9a5248da5767e4ec2e5310d459a6f20c820008267d1b500`. Phần ghi lỗi nối sau prefix nằm ngoài lượt đọc này. Replay dùng mock cho snapshot ledger, truy vấn PID và socket. Kiểm pin mã nguồn trong replay dùng SHA R2 lịch sử. Ca mock tạo mới kiểm SHA thực của mã đã vá.

Tám ca đạt qua constructor thật, bao gồm sai nguồn, sai PID, sai thời điểm khởi động, tham chiếu thiếu hoặc sai, hỏng prefix, member chỉ dùng khi lỗi, tệp riêng xung đột và cách đọc của slot cũ.

```sh
python3 -I -S -B planning/betasim25/repair02/postflight-guardian-launch/test_guardian_launch_member.py
```

Đã đối chiếu candidate R2 và các bộ file bảo vệ R1, ENDURE. Quỹ chẩn đoán vẫn ở 1.646.592 / 1.646.592 byte. Mã vá được kiểm trong thư mục tạm đã dọn. Chưa chạy lại Android–SITL.
