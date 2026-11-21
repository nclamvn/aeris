# EVIDENCE-CANDIDATE04

Candidate host runtime đã niêm phong và kiểm pins, nhưng admission thực tế bị từ chối. Không dùng trạng thái đóng gói làm nghiệm thu Android/SITL.

ZIP: runtime/polygon-capsule.zip
SHA-256: 016f9e9f9d5afde7efda8501631c421cd46a5ec7578649439c48bba4e3308fdf

release-lock.json liên kết đúng APK development cũ, ZIP, bootstrap, supervisor và profile. Không build/ký APK mới. ZIP này không phải APK để cài trực tiếp lên điện thoại.

Từ gốc AERIS, kiểm SHA:

```sh
shasum -a 256 planning/evidence-candidate04/runtime/polygon-capsule.zip
```

Kiểm admission chỉ đọc, không thêm --execute:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 planning/evidence-candidate04/runtime/launcher.py --candidate "$PWD/planning/evidence-candidate04/runtime/polygon-capsule.zip" --sha256 016f9e9f9d5afde7efda8501631c421cd46a5ec7578649439c48bba4e3308fdf
```

Exit 2 với REFUSED là kết quả đã quan sát, không phải lý do bỏ guard. Guardian thiếu 581.888 byte trong mô hình toàn vòng đời 15 vai trò. Không tăng trần, hoàn quỹ lỗi, archive/reset journal hay mở slot để thử tiếp.

Bằng chứng: admission-final.stdout (launcher thật, 6 khóa, host thật), qualification.json (manifest/closed contract/pins và nguồn EVIDENCE-WRITER03 đúng byte), sealed-mock.json (4 ca hai tiến trình Python thật từ ZIP, dùng inventory/sourceIdentity giả lập), driver-inspection.json (15 nhánh CLI chỉ inspect, không actor), integrity.json.

Chẩn đoán build-first và qualification-first giữ lỗi draft trước niêm phong. Inspector đầu từ chối đúng vì chưa có Selection; bản kiểm cuối dùng source Selection dưới sáu khóa thật, không tạo AdmissionWriter hay quyền thực thi. Nó không biến admission REFUSED thành PASS.

Bộ prepare/build có thể tái tạo và đối chiếu candidate nhưng không ghi đè. Không tái sử dụng slot m5401. Các slot mới m5501…/r931… đều chưa được mở. Chỉ mở G1/native/cold boot và SITL ngắn sau khi admission đạt theo cùng bộ APK–ZIP–profile và đủ các cổng trước đó. Không coi bốn mock mới hoặc 15 inspect là lượt bay thật.
