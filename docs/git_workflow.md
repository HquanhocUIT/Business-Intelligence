# Quy trình feature → dev → main

Repo: `HquanhocUIT/Business-Intelligence`. Quân là chủ repo `HquanhocUIT`;
Nguyên dùng tài khoản riêng với quyền collaborator Write, không dùng chung
tài khoản chủ repo. Email không đủ để xác định username GitHub hay mời collaborator.

## Phát triển và merge

1. Lấy `dev` mới nhất, tạo nhánh `nguyen/<viec>` hoặc `quan/<viec>` từ `dev`.
2. Chạy `python -m pip check`, `python -m unittest discover -s tests -v` bằng venv.
   Push nhánh lên GitHub cũng tự chạy CI để kiểm tra trước khi mở PR.
3. Push nhánh tính năng và mở PR **base dev**.
4. CI, PR policy và PR format phải xanh, nhánh cập nhật, giải quyết thảo luận.
   Không yêu cầu review hoặc approval của người khác. Merge vào `dev` khi đủ điều kiện.
5. Khi sẵn sàng phát hành, **HquanhocUIT** tạo PR **head dev → base main**.
   Sau khi các check xanh, chỉ HquanhocUIT thực hiện merge.

Cả `dev` và `main` đều yêu cầu 0 approval; không có yêu cầu code-owner review
hay last-push approval. Người có quyền merge có thể merge PR sau khi các điều
kiện CI và bảo vệ nhánh được đáp ứng.
Nguyên không được tạo PR tính năng vào `main`, kể cả khi CI Python xanh.
Không bật tự động xóa nhánh để giữ `dev` sau khi merge.

Khi GitHub báo nhánh chưa cập nhật với base, đồng bộ trước rồi để CI chạy lại.
Sau khi merge phát hành, có thể đưa commit mới của main về dev qua nhánh riêng:

```powershell
git fetch origin
git switch -c quan/sync-main origin/dev
git merge origin/main
git push -u origin quan/sync-main
# Mở PR quan/sync-main -> dev và đợi các check bắt buộc thành công.
```

Không mở PR `main → dev` trực tiếp vì policy chỉ cho phép luồng phát triển trên.
Chỉ đồng bộ khi có commit cần đưa về dev; không tạo PR rỗng.

## Title và description của PR

Title theo mẫu `type(scope): mô tả ngắn` hoặc `type: mô tả ngắn`, tối đa
100 ký tự, một dòng. Type viết thường, chọn một trong:
`feat`, `fix`, `docs`, `test`, `ci`, `refactor`, `perf`, `build`, `chore`, `revert`.
Scope không bắt buộc; nếu có thì dùng chữ thường không dấu, số, `_` hoặc `-`,
ví dụ `knn`, `data_mining`, `pr`. Có thể thêm `!` trước dấu `:` khi có thay đổi
không tương thích. Phần mô tả nêu thay đổi cụ thể, viết tiếng Việt hoặc tiếng Anh.

Ví dụ title:

- `feat(knn): thêm huấn luyện với 15 biến`
- `fix(dataset): giữ mã bưu chính ở dạng chuỗi`
- `ci(pr): kiểm tra title và description`
- `chore: phát hành kết quả từ dev sang main`

Description dùng đúng ba heading cấp 2, theo thứ tự dưới đây. Có thể thêm
bullet hoặc heading cấp 3 trong từng mục; mỗi mục phải có nội dung thực tế.

```markdown
## 1. Vấn đề
PR chưa kiểm tra định dạng nên thiếu thông tin để review.

## 2. Sửa
Thêm CI kiểm tra title và ba mục description, cập nhật PR template.

## 3. Minh chứng
Đã chạy python -m unittest discover -s tests -v: các test thành công.
Kèm link CI hoặc ảnh/log kiểm tra nếu có.
```

Mục 1 nêu tình huống/ảnh hưởng; mục 2 nêu thay đổi và kết quả sau sửa;
mục 3 ghi lệnh kiểm tra và kết quả, link CI, ảnh/log hoặc kiểm tra thủ công.
PR chỉ sửa docs vẫn ghi nội dung đã đọc lại và cách đối chiếu đường dẫn.
Không để mục trống hoặc chỉ giữ comment hướng dẫn, checkbox rỗng, `TODO`,
`TBD`, `N/A`, `...`. Không dùng heading trong code block để thay heading thật.

Template nằm tại `.github/PULL_REQUEST_TEMPLATE.md`. Check `PR format` chạy
lại khi mở PR, sửa title/description, push commit mới, mở lại hoặc chuyển sang
ready for review. Sửa title/description rồi đợi check mới; không cần tạo commit
chỉ để sửa mô tả PR. Quy tắc này áp dụng cho cả PR vào dev và main.

## CI kiểm tra gì

- Workflow `Python CI`: Python 3.11 trên Windows và Ubuntu, cài đúng requirements,
  kiểm tra phụ thuộc, syntax, hợp đồng cấu hình/feature và chạy synthetic ML smoke test.
- Kiểm tra Row ID không rỗng/trùng/giao nhau nếu đã có file chia tập. Khi chưa có
  cả ba file, test skip; khi mới có một phần, test fail.
- Workflow `PR routing policy`: check `PR policy` dùng **commit base** tin cậy,
  chạy bằng event `pull_request` với quyền chỉ đọc, không cài dependency của PR.
  Dùng event này vì GitHub chặn mặc định `pull_request_target` trên các repo
  công khai bị ảnh hưởng từ 02/12/2026; không cần mở quyền event đó để kiểm tra PR.
- Workflow `PR format`: kiểm tra title và ba mục description từ event PR,
  không cài thư viện. Workflow dùng `pull_request`, quyền chỉ đọc và không nhận secrets.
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
| dev | Bắt buộc PR, 0 approval, check `CI`, `PR policy`, `PR format`, nhánh cập nhật, giải quyết thảo luận |
| main | Bắt buộc PR từ dev do HquanhocUIT tạo, check `CI`, `PR policy`, `PR format`, nhánh cập nhật, giải quyết thảo luận |
| Cả hai | Áp dụng protection cả admin; cấm force-push và xóa |

Ruleset riêng `main-owner-only` chặn cập nhật main với mọi người trừ tài khoản
`HquanhocUIT` (User ID 205644525), dùng `actor_type: User`, `bypass_mode: exempt`.
Miễn áp dụng chỉ dành cho quy tắc `update` trong ruleset này; không bỏ qua
yêu cầu PR/check của branch protection. Chủ repo có thể merge bình thường khi
các điều kiện đó đã đạt, không cần chọn bypass toàn bộ yêu cầu trong giao diện.
Không cấp Admin hay quyền sửa ruleset cho cộng tác viên nếu muốn giữ cấu hình này.
Chủ repo vẫn có khả năng sửa setting quản trị.

Nếu tất cả check đã xanh nhưng hiện `Cannot update this protected ref`, kiểm tra
ruleset này đang miễn đúng User ID của chủ repo, thay vì chỉ cấp bypass `always`
cho vai trò admin. Không tắt các check để giải quyết lỗi quyền cập nhật.

Không dùng CODEOWNERS để tự động yêu cầu review. Trách nhiệm từng người được
ghi trong README và project_rules; phân công không tạo điều kiện approval khi merge.

## Khởi tạo repo trống

Lần đầu phải push commit nền chứa workflow lên main và tạo dev cùng commit
trước khi bật protection. Đây là bước bootstrap duy nhất; mọi thay đổi sau
đó theo luồng PR trên. Không dùng force-push.

Tham khảo cơ chế GitHub: [branch protection](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)
và [API rulesets](https://docs.github.com/en/rest/repos/rules).
Thay đổi event: [GitHub chặn pull_request_target mặc định](https://github.blog/changelog/2026-12-02-github-actions-will-block-pull-request-target-by-default-in-affected-public-repo/).
