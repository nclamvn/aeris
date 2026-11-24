# stack/ · thân chính AERIS

Một bản duy nhất của mã đang sống trên đường Android–SITL. Dựng tất định bằng `python3 -B stack/tools/build_stack.py`; kiểm bằng `--check`.

| Thư mục | Nội dung | Nguồn |
|---|---|---|
| `runtime/aeris_runtime/` | Runtime host (223 file) | Base đóng băng `99a987c3…` + chuỗi 10 capsule tới `b2efcc48…` (NATIVE-CONSOLE03) |
| `runtime/pilot/`, `runtime/planning/` | Bao đóng import của runtime (60 file) | Sao chép nguyên byte, giữ nguyên đường dẫn module |
| `android/` | Nguồn app Android (18 file) | Đúng 18 input của APK `6ead6b3d…` theo biên nhận build |
| `runtime/planning/betasimrc02/runtime-betasim25-repair02/node/` và bao đóng | Host companion Node (95 file, codec MAVLink JS) | Ba file capsule đặt ở đúng chỗ bộ nạp niêm phong phân giải; còn lại chép nguyên byte |
| `sim/kernel/kernel.c` | Nguồn C của `_sim32_kernel` | `pilot/sim32/kernel.c` |

`MANIFEST.json` ghi SHA-256 và nguồn gốc của từng file.

Mọi file phải bằng SHA niêm phong trong `MANIFEST.json`, hoặc có mặt trong `CHANGES.json` kèm SHA cũ, SHA mới và ADR. `build_stack.py --check` kiểm cả hai.

## Kiểm tra

```sh
cd stack && make check
```

Gồm nguồn gốc byte, cú pháp Python và Node, cổng import, test làn nhanh và vector vàng MAVLink. Khoảng 9 giây. `make kernel` build kernel vật lý cho interpreter hiện tại nếu chưa có.

## Làn chạy (ADR-116)

`AERIS_LANE=fast` cho phát triển; mặc định là làn niêm phong. Kết quả làn nhanh không phải bằng chứng nghiệm thu.

## Ghi chú

- `nodeClosureMissing` trong manifest liệt kê `pilot/workbench02/workflow.mjs`: đây là chuỗi trong một lệnh `replace()`, không phải import thật.
- Tên `pilot/` và `planning/` trong `runtime/` được giữ để import không đổi.
