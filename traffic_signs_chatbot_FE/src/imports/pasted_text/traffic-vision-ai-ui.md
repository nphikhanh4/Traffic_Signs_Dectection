Design a modern light-themed chatbot web application UI for a Vietnamese traffic sign recognition AI system. The interface should feel professional, clean, and safety-focused — inspired by traffic signage aesthetics: clear visual hierarchy, bold iconography, and a trustworthy color palette.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
OVERALL LAYOUT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Frame size: 1440×900px (desktop web app).
Two-panel layout:
• Left sidebar: 280px expanded / 60px collapsed (icon-only)
• Main chat area: fills the remaining space

Page background: #F5F8FC (near-white with a subtle cool blue tint).
White cards and panels. Rounded corners 8–12px. Subtle shadows: box-shadow 0 2px 8px rgba(0,0,0,0.08).

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LEFT SIDEBAR
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Background: #FFFFFF. Top accent strip: 3px horizontal gradient bar from #1A7FD4 → #27AE60 (echoing traffic light colors).

[Logo area — top]
Traffic sign icon (red circle with a white camera/scan symbol inside, like a recognition badge) + app name "TrafficVision AI" in bold 16px. Collapse arrow button (←) on the right edge. When collapsed, show icon only.

[New Chat Button]
Full-width button, label "＋ Cuộc trò chuyện mới", background #1A7FD4, white text, 8px radius, 44px tall.

[Chat History List — scrollable]
Group entries by: Hôm nay / Hôm qua / Tuần này.
Each item: small chat icon + truncated conversation title (e.g. "Biển báo cấm quay đầu") + timestamp.
Hover state: light blue tint background (#E8F3FC).
Active state: bold title + 3px left border in #1A7FD4.

[Sidebar bottom — User section]
Slightly darker background (#EEF2F7). User circular avatar (36px) + display name "Nguyễn Văn A" + role tag "Thành viên". Right side: gear (settings) icon + logout icon.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
MAIN CHAT AREA — TOP HEADER BAR
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Height: 60px. Background: white. Bottom border: 0.5px rgba(0,0,0,0.08).
Left: page title "Nhận diện biển báo giao thông" (16px, 600 weight).
Right: model badge pill "GPT-4o Vision" (outlined, small) + export icon button + info icon button.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
WELCOME / EMPTY STATE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Centered vertically in the chat area.
Large illustrated icon: traffic warning sign (triangle or circle, red border) with a camera/AI scan symbol inside (80×80px).
Heading (20px, 600): "Xin chào! Tôi có thể giúp gì cho bạn?"
Subtext (14px, muted): "Tải ảnh biển báo giao thông lên để nhận diện, hoặc đặt câu hỏi về luật giao thông Việt Nam."
Below: 4 suggestion chip buttons (pill shape, border, no fill):
  • "📷 Tải ảnh biển báo lên"
  • "🔍 Biển báo này có nghĩa gì?"
  • "📋 Danh sách biển báo phổ biến"
  • "🗺 Tra cứu theo vùng"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CHAT MESSAGE AREA (scrollable)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
User messages: right-aligned bubble, background #1A7FD4, white text, 12px radius, max-width 60%.
AI messages: left-aligned, white card with border (0.5px rgba(0,0,0,0.1)), dark text, max-width 70%.

AI avatar: small orange traffic-cone robot icon (28px circle).
User avatar: circular photo avatar (28px).
Timestamp shown below each message group (12px, muted).

AI responses can include:
• Plain text paragraphs
• A "Sign Result Card" (see Components below)
• A table of sign meanings (alternating row backgrounds)

Image upload preview: when an image is attached, show a small thumbnail (80×80px) above the input bar with an "×" remove button in the top-right corner.

Loading / thinking state: three animated dots inside an AI bubble. A subtle horizontal sweep scan line animation over the uploaded image thumbnail while processing.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
INPUT BAR (sticky bottom)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Height: 72px. White background. Top shadow: 0 -2px 12px rgba(0,0,0,0.06).
Full-width rounded input field (border 0.5px, radius 24px, height 48px).
Left icons (inside field): image upload icon + camera icon.
Right: send button — blue circle (#1A7FD4), white arrow icon, 40px diameter.
Placeholder text: "Nhập câu hỏi hoặc tải ảnh biển báo lên..."

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
COMPONENTS — SIGN RESULT CARD
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
White card, 10px radius, shadow 0 2px 8px rgba(0,0,0,0.08), width ~320px.
• Top: detected sign image centered (120×120px, lightly bordered, rounded 8px)
• Sign code: "W.245" (12px, muted, monospace)
• Sign name (bold, 15px): e.g. "Biển báo cấm vượt xe"
• Confidence bar: thin progress bar (green ≥ 85%, amber 60–84%, red < 60%) + label "Độ chính xác: 97%"
• Category badge: pill chip — "Cấm" (red), "Nguy hiểm" (amber), "Hiệu lệnh" (blue), "Chỉ dẫn" (green)
• Bottom row: two small action buttons — "Xem chi tiết" and "Tra cứu văn bản"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
COMPONENTS — SIGN CATEGORY BADGES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Pill shape, 12px font, 500 weight, colored bg + dark matching text:
• Cấm → bg #FDEDEC, text #A93226
• Nguy hiểm → bg #FEF3E2, text #B8770F
• Hiệu lệnh → bg #E8F3FC, text #0A5A9E
• Chỉ dẫn → bg #E9F7EF, text #1A7A42

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
COLOR PALETTE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Page BG:         #F5F8FC
Card/Panel:      #FFFFFF
Secondary BG:    #EEF2F7
Primary Blue:    #1A7FD4   Light: #E8F3FC   Dark: #0A5A9E
Amber (Warning): #F5A623   Light: #FEF3E2   Dark: #B8770F
Green (Success): #27AE60   Light: #E9F7EF   Dark: #1A7A42
Red (Danger):    #E74C3C   Light: #FDEDEC   Dark: #A93226
Text Primary:    #1A1A2E
Text Secondary:  #5A5A72
Text Hint:       #9A9AAF
Border light:    rgba(0,0,0,0.08)
Border medium:   rgba(0,0,0,0.15)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TYPOGRAPHY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Font family: "Be Vietnam Pro" (Google Fonts — has full Vietnamese support). Fallback: "Nunito", "Inter".
H1: 24px / 600 weight
H2: 18px / 600 weight
Body: 15px / 400 weight / line-height 1.6
Label/Caption: 12px / 500 weight
Monospace (sign codes): "JetBrains Mono" or "Fira Code"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SHADOWS & DEPTH
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Card shadow:          0 2px 8px rgba(0,0,0,0.08)
Floating input bar:   0 -2px 12px rgba(0,0,0,0.06)
Active sidebar item:  inset 3px 0 0 #1A7FD4
Sidebar (right edge): 1px solid rgba(0,0,0,0.06)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
EMPTY HISTORY STATE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
In the sidebar history section when no chats exist: small illustration of a straight road stretching into the distance + muted text "Chưa có lịch sử. Bắt đầu cuộc trò chuyện mới!"