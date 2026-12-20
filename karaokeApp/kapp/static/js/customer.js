function changeBookingDate() {
    let bookingDate = document.getElementById('booking-date')
    const roomId = new URLSearchParams(window.location.search).get('id')
    fetch('/api/booking/room', {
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