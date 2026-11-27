DSFinV-K Check — kiểm tra dữ liệu máy tính tiền trước khi cơ quan thuế kiểm tra
================================================================================

CÀI ĐẶT (một lần)
1. Cài Python 3.10 trở lên từ https://www.python.org/downloads/windows/
   (khi cài, đánh dấu "Add python.exe to PATH").
2. Nhấp đúp "Install (run once).bat". Biểu tượng "DSFinV-K Check" sẽ xuất hiện trên Desktop.

KIỂM TRA TRONG TRÌNH DUYỆT
1. Nhấp đúp "DSFinV-K Check". Một cửa sổ đen mở ra, rồi trình duyệt mở trang kiểm tra.
   Giữ cửa sổ đen mở trong khi dùng.
2. Kéo thả file .zip hoặc thư mục bản xuất vào trang (hoặc bấm "Chọn tệp zip" / "Chọn thư mục").
   File .zip tải từ Google Drive chứa nhiều bản xuất cũng được: mỗi bản xuất được kiểm tra riêng.
3. Bấm "Tải lên và kiểm tra". Xem kết quả ở các thẻ Tổng quan, Kết quả chi tiết (giống file Excel)
   và Tải về (Excel, báo cáo HTML, CSV, hoặc tất cả trong một file .zip). Đổi ngôn ngữ bằng nút VI / EN.
4. Xong thì đóng cửa sổ đen. Mọi dữ liệu đã tải lên và kết quả được xóa; muốn xem lại thì chạy lại.

Dữ liệu chỉ nằm trên máy này: trang chỉ mở được trên chính máy này (127.0.0.1), không gửi đi đâu.

KIỂM TRA NHANH KHÔNG CẦN TRÌNH DUYỆT
Kéo file .zip / thư mục bản xuất thả lên biểu tượng "DSFinV-K Check".
Báo cáo được lưu trong thư mục "Reports" cạnh công cụ.

---

INSTALL (once)
1. Install Python 3.10 or newer from https://www.python.org/downloads/windows/
   (tick "Add python.exe to PATH").
2. Double-click "Install (run once).bat". A "DSFinV-K Check" shortcut appears on the desktop.

CHECK IN THE BROWSER
1. Double-click "DSFinV-K Check". A black window opens, then the checker opens in your browser.
   Keep the black window open while you use it.
2. Drop the export's .zip or folder on the page (or use "Choose zip file" / "Choose folder").
   A Google Drive download holding several exports is fine: each export is checked separately.
3. Click "Upload and check". See the results in Dashboard, Findings (same as the Excel file)
   and Downloads (Excel, HTML report, CSV, or everything as one .zip). Switch language with VI / EN.
4. When done, close the black window. All uploads and results are deleted; run the check again to see them.

Data stays on this PC: the page only opens on this computer (127.0.0.1) and nothing is sent anywhere.

QUICK CHECK WITHOUT THE BROWSER
Drag the .zip / export folder onto the "DSFinV-K Check" shortcut.
Reports are saved in the "Reports" folder next to the tool.

Updating: unzip the new version over this folder and run "Install (run once).bat" again.
If Windows blocks the scripts: right-click the downloaded .zip > Properties > Unblock, then unzip again.
