function changeBookingDate() {
    let bookingDate = document.getElementById('booking-date')
    const roomId = new URLSearchParams(window.location.search).get('id')
    fetch('/api/booking/room/get_idle_time', {
        method: 'post',
        body: JSON.stringify({
            'booking_date': bookingDate.value,
            'room_id': roomId
        }),
        headers: {
            'Content-Type': 'application/json'
        }
    }).then(res => res.json()).then(data => {
        let labelDate = document.getElementById('label-date')
        labelDate.innerText = data.booking_date
        let idleTime = document.getElementById('idle-time')
        idleTime.innerText = data.idle_time
    })
}

function processBooking(roomId) {
    fetch('/api/booking/room/process_booking', {
        method: 'post',
        body: JSON.stringify({
            'number_of_people': document.getElementById('number-of-people').value,
            'booking_date': document.getElementById('booking-date').value,
            'start_time': document.getElementById('start-time').value,
            'end_time': document.getElementById('end-time').value,
            'user_id': '1',
            'room_id': roomId
        }),
        headers: {
            'Content-Type': 'application/json'
        }
    }).then(res => res.json()).then(data => {
        console.info(document.getElementById('booking-date').value)
        if (data.result_process === true) {
            alert("Bạn đã đặt phòng thành công!")
            window.location.href = '/booking'
        } else {
            alert("Thông tin nhập không hợp lệ, vui lòng thử lại!")
        }
    })
}