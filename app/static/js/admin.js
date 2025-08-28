// app/static/js/admin.js
document.addEventListener('DOMContentLoaded', function() {
    // Xác nhận trước khi xóa người dùng
    const deleteLinks = document.querySelectorAll('.delete');
    deleteLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            if (!confirm('Bạn có chắc chắn muốn xóa người dùng này? Hành động này không thể hoàn tác!')) {
                e.preventDefault();
            }
        });
    });

    // Tùy chọn: Tự động làm mới danh sách (bỏ comment nếu cần)
    // setInterval(() => location.reload(), 60000); // Làm mới sau 60 giây
});