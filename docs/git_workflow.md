# Quy trình feature → dev → main

Repo: `HquanhocUIT/Business-Intelligence`. Quân là chủ repo `HquanhocUIT`;
Nguyên dùng tài khoản riêng với quyền collaborator Write, không dùng chung
tài khoản chủ repo. Email không đủ để xác định username GitHub hay mời collaborator.

## Phát triển và review

1. Lấy `dev` mới nhất, tạo nhánh `nguyen/<viec>` hoặc `quan/<viec>` từ `dev`.
2. Chạy `python -m pip check`, `python -m unittest discover -s tests -v` bằng venv.
   Push nhánh lên GitHub cũng tự chạy CI để kiểm tra trước khi mở PR.
3. Push nhánh tính năng và mở PR **base dev**.
4. CI và PR policy phải xanh, người còn lại approve, giải quyết thảo luận.
   Commit mới làm mất approval cũ. Merge vào `dev` sau khi đủ điều kiện.
5. Khi sẵn sàng phát hành, **HquanhocUIT** tạo PR **head dev → base main**.
   Sau khi các check xanh, chỉ HquanhocUIT thực hiện merge.

`main` không đòi một approval cho PR phát hành: chủ repo là người tạo PR và
không thể tự approve. Việc review tính năng đã được yêu cầu ở `dev`.
Nguyên không được tạo PR tính năng vào `main`, kể cả khi CI Python xanh.
Không bật tự động xóa nhánh để giữ `dev` sau khi merge.

Khi GitHub báo nhánh chưa cập nhật với base, đồng bộ trước rồi để CI chạy lại.
Sau khi merge phát hành, có thể đưa commit mới của main về dev qua nhánh riêng:

```powershell
git fetch origin
git switch -c quan/sync-main origin/dev
git merge origin/main
git push -u origin quan/sync-main
# Mở PR quan/sync-main -> dev, chạy CI và review như bình thường.
```

Không mở PR `main → dev` trực tiếp vì policy chỉ cho phép luồng phát triển trên.
Chỉ đồng bộ khi có commit cần đưa về dev; không tạo PR rỗng.

## CI kiểm tra gì

- Workflow `Python CI`: Python 3.11 trên Windows và Ubuntu, cài đúng requirements,
  kiểm tra phụ thuộc, syntax, hợp đồng cấu hình/feature và chạy synthetic ML smoke test.
- Kiểm tra Row ID không rỗng/trùng/giao nhau nếu đã có file chia tập. Khi chưa có
  cả ba file, test skip; khi mới có một phần, test fail.
- Workflow `PR routing policy`: check `PR policy` dùng **commit base** tin cậy,
  không chạy code PR trong `pull_request_target`, không cài dependency của PR.
- `CI` là check tổng hợp, chỉ xanh nếu toàn bộ ma trận test thành công.
- Thêm kiểm thử vào `tests/` cùng code ML thực tế khi triển khai; smoke test
  synthetic hiện tại không chứng minh hiệu năng hay kết quả trên CSV Superstore.

## Cấu hình GitHub thực thi quyền merge

File `.github/protection/*.json` mô tả cấu hình quản trị, không tự có hiệu lực
chỉ vì được commit. Chủ repo áp dụng qua API bằng:

```powershell
python scripts/github_admin.py inspect
python scripts/github_admin.py configure
python scripts/github_admin.py verify
```

Script dùng Git Credential Manager trên máy, không ghi token vào repo/output.
Cần có Git, quyền admin và credential GitHub đã đăng nhập.

| Nhánh | Quy tắc |
| --- | --- |
| dev | Bắt buộc PR, 1 approval, check `CI` và `PR policy`, nhánh cập nhật, giải quyết thảo luận |
| main | Bắt buộc PR từ dev do HquanhocUIT tạo, check `CI` và `PR policy`, nhánh cập nhật, giải quyết thảo luận |
| Cả hai | Áp dụng protection cả admin; cấm force-push và xóa |

Ruleset riêng `main-owner-only` chặn cập nhật main với mọi người trừ vai trò
Repository Admin. Chỉ HquanhocUIT đang có vai trò này. Bypass của ruleset đó
chỉ áp dụng quy tắc cập nhật; không bỏ qua yêu cầu PR/check của branch protection.
Không cấp Admin cho Nguyên hoặc tài khoản khác nếu muốn giữ quyền merge main
chỉ cho chủ repo. Chủ repo vẫn có khả năng sửa setting quản trị.

CODEOWNERS yêu cầu thông báo review với thay đổi CI/chính sách; không bật
required code-owner review để tránh PR do chủ repo tạo bị kẹt tự approve.

## Khởi tạo repo trống

Lần đầu phải push commit nền chứa workflow lên main và tạo dev cùng commit
trước khi bật protection. Đây là bước bootstrap duy nhất; mọi thay đổi sau
đó theo luồng PR trên. Không dùng force-push.

Tham khảo cơ chế GitHub: [branch protection](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)
và [API rulesets](https://docs.github.com/en/rest/repos/rules).
