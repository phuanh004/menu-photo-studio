# 🤖 Set up with Muse

Muse has its own computer, so you install nothing. Open a **new side chat** in Muse and paste the prompts in order. [Tiếng Việt](#-tiếng-việt) is below.

Your photos go to Muse, a Meta service. Scenes are generated with your own Muse plan.

## 1️⃣ Set up once

```text
Set up a menu photo studio for me on your own computer.

1. Clone https://github.com/phuanh004/menu-photo-studio and read README.md, PLAYBOOK.md, skills/food-photo/SKILL.md and skills/food-photo/muse.md.
2. Run ./setup.sh --mask. If python3-venv is missing, install it. If rembg does not fit in memory, run ./setup.sh without --mask.
3. Run: .venv/bin/python -m foodphoto tools --agent muse
4. Save it as a skill called "menu photo" so you can use it in any chat.

Rules for every photo:
- The food in the final photo must be my real food. Generate only the table and background.
- Never change my original photo. Keep all photos in jobs/ and never upload or commit them.
- Generate one image per photo, unless I ask for another.
- Talk to me in simple words and tables, never JSON or code.
- I always choose the final version.

When you are done, tell me in one short message: did it work, which tools you will use, and what I should send you.
```

## 2️⃣ For each dish

Attach **your dish photo** and, if you have one, **a photo whose style you like**. The original camera file is best.

```text
Use the menu photo skill on this dish photo. The other photo shows only the style I like: background, light and mood. Do not copy its food, dishes or logo.

You may work alone until the final choice. Then show me the versions side by side, tell me what you see at the edges when you zoom in, and recommend a version for the menu, for delivery apps and for social posts.
```

No style photo? Write: `Use a dark mahogany table with warm light.` and Muse will use your own photo as the reference.

## 3️⃣ Choose

```text
I choose version 4 for the menu. Send me the full-size file.
```

## 4️⃣ If something looks wrong

| You see | Write |
|---|---|
| Part of the dish is missing | `The mask is missing the ... Fix the mask and redo the steps after it.` |
| A hand or old background is still there | `There is still a ... at the ... edge. Remove it in the refine step.` |
| Food looks too orange, dark or bright | `Make the food a little less orange. Change one setting and show me before and after.` |
| The table looks wrong | `Generate one more table: ...` |

## 🇻🇳 Tiếng Việt

Mở **một chat mới** trong Muse rồi dán lần lượt. Ảnh sẽ được gửi lên Muse (dịch vụ của Meta) và dùng gói Muse của bạn.

**Bước 1: Cài đặt, chỉ làm một lần**

```text
Cài giúp mình bộ công cụ làm ảnh menu trên máy của bạn.

1. Clone https://github.com/phuanh004/menu-photo-studio rồi đọc README.md, PLAYBOOK.md, skills/food-photo/SKILL.md và skills/food-photo/muse.md.
2. Chạy ./setup.sh --mask. Nếu thiếu python3-venv thì cài thêm. Nếu không đủ bộ nhớ cho rembg thì chạy ./setup.sh, bỏ --mask.
3. Chạy: .venv/bin/python -m foodphoto tools --agent muse
4. Lưu thành skill tên "menu photo" để dùng được trong mọi chat.

Quy tắc cho mọi ảnh:
- Món ăn trong ảnh cuối phải là món thật của mình. Chỉ tạo mới cái bàn và phông nền.
- Không sửa ảnh gốc. Để ảnh trong thư mục jobs/, không đăng hay commit lên đâu cả.
- Mỗi món chỉ tạo một ảnh, trừ khi mình yêu cầu thêm.
- Trả lời mình bằng tiếng Việt, lời dễ hiểu và bảng, không gửi JSON hay code.
- Mình luôn là người chọn ảnh cuối cùng.

Xong thì nhắn ngắn gọn: cài được chưa, bạn sẽ dùng công cụ nào, và mình cần gửi gì.
```

**Bước 2: Cho mỗi món.** Đính kèm **ảnh món ăn** (ảnh gốc từ máy là tốt nhất) và **ảnh có phong cách bạn thích**, nếu có.

```text
Dùng skill menu photo cho ảnh món ăn này. Ảnh còn lại chỉ để tham khảo phong cách: nền, ánh sáng, không khí. Đừng chép món ăn, chén dĩa hay logo trong đó.

Bạn cứ tự làm hết các bước cho tới lúc chọn ảnh cuối. Sau đó cho mình xem các phiên bản cạnh nhau, nói rõ khi phóng to thì viền món ăn trông thế nào, và gợi ý nên dùng bản nào cho menu, cho app giao đồ ăn và cho mạng xã hội.
```

Không có ảnh phong cách thì viết thêm: `Dùng bàn gỗ gụ tối màu, ánh sáng ấm.`

**Bước 3: Chọn ảnh**

```text
Mình chọn bản số 4 cho menu. Gửi mình file kích thước đầy đủ nhé.
```

**Nếu chưa ưng**, cứ nói bình thường, ví dụ: `Viền bên trái còn dính nền cũ, xoá giúp mình ở bước refine.` hoặc `Món ăn hơi cam quá, giảm bớt một chút rồi cho mình xem trước và sau.`
