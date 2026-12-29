function changeBookingDate() {
    fetch('/api/customer/booking/room/get_idle_time', {
        method: 'post',
        body: JSON.stringify({
            'booking_date': document.getElementById('booking-date').value,
            'room_id': document.getElementById('room_id').value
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
    fetch('/api/customer/booking/room/process_booking', {
        method: 'post',
        body: JSON.stringify({
            'number_of_people': document.getElementById('number-of-people').value,
            'booking_date': document.getElementById('booking-date').value,
            'start_time': document.getElementById('start_time').value,
            'end_time': document.getElementById('end_time').value,
            'room_id': roomId
        }),
        headers: {
            'Content-Type': 'application/json'
        }
    }).then(res => res.json()).then(data => {
        console.info(document.getElementById('booking-date').value)
        if (data.result_process === true) {
            alert("Bạn đã đặt phòng thành công!")
            window.location.href = '/customer/booking'
        } else {
            alert("Thông tin nhập không hợp lệ, vui lòng thử lại!")
        }
    })
}

function changeTimeSlot(pricePerHour) {
    let startTime = document.getElementById('start_time').value
    let endTime = document.getElementById('end_time').value
    let labelTotalCost = document.getElementById("label_total_cost")
    if (startTime >= endTime) {
        labelTotalCost.innerText = "..."
    } else {
        labelTotalCost.innerText = ((Number(endTime.split(":")[0]) - Number(startTime.split(":")[0])) * Number(pricePerHour)).toLocaleString('en')
    }
}

document.addEventListener('DOMContentLoaded', function () {

    // Lắng nghe sự kiện chuyển tab
    document.querySelectorAll('a[data-bs-toggle="tab"]')
        .forEach(tab => {

            tab.addEventListener('shown.bs.tab', function (event) {

                const typeServiceId = event.target.getAttribute('href').split('-')[1];
                const orderId = document.getElementById('order_id').value

                loadService(typeServiceId, orderId);
            });
        });

    // Tải dữ liệu tab đầu tiên
    const firstTab = document.querySelector(
        'a[data-bs-toggle="tab"].active'
    );

    if (firstTab) {
        const typeServiceId = firstTab.getAttribute('href').split('-')[1];
        const orderId = document.getElementById('order_id').value
        loadService(typeServiceId, orderId);
    }
});

function loadService(typeServiceId, orderId) {
    fetch(`/api/customer/services/order/load_service/${typeServiceId}`, {
        method: 'get'
    }).then(res => res.json()).then(data => {
        const services = data.services;
        const selectedTab = document.querySelector(
            `#cate-${typeServiceId} .service-list`
        );

        selectedTab.innerHTML = '';

        services.forEach(service => {
            selectedTab.innerHTML += `
                <div class="col-md-3 col-6 p-2">
                    <div class="card">
                        <img class="card-img-top" style="height:250px; object-fit: cover;" src="${service.room_image}" alt="Card image">
                        <div class="card-body">
                            <h4 class="card-title">${service.name_service}</h4>
                            <p class="card-text">Giá: ${service.price.toLocaleString('en')}đ / phần</p>
                            <p class="card-text">Số lượng:</p>
                            <div class="btn-group gap-2 mb-2">
                                <button type="button" onclick="changeQuantity(${service.id}, -1); calServiceCost(${service.id}, ${service.price})" class="btn btn-primary">-</button>
                                <input id="quantity-${service.id}" type="text" oninput="calServiceCost(${service.id}, ${service.price})" class="form-control text-center quantity" style="width: 100px" value="1"/>
                                <button type="button" onclick="changeQuantity(${service.id}, 1); calServiceCost(${service.id}, ${service.price})" class="btn btn-primary">+</button>
                            </div>
                            <p id="total-cost-${service.id}" class="card-text">Tổng tiền: ${service.price.toLocaleString('en')}đ</p>
                            <button onclick="addServiceToCart(${service.id}, ${orderId})" class="btn btn-primary">Gọi món</button>
                        </div>
                    </div>
                </div>
            `;
        });
    })
}

function changeQuantity(serviceId, value) {
    const input = document.getElementById(`quantity-${serviceId}`)
    let quantity = parseInt(input.value)
    quantity += value

    if (quantity < 1) {
        quantity = 1
    }
    if (quantity > 99) {
        quantity = 99
    }

    input.value = quantity.toString()
}

function calServiceCost(serviceId, servicePrice) {
    const totalCostOutput = document.getElementById(`total-cost-${serviceId}`)
    let quantity = parseInt(document.getElementById(`quantity-${serviceId}`).value)
    totalCostOutput.innerText = `Tổng tiền: ${(servicePrice * quantity).toLocaleString('en')}đ`
}

function addServiceToCart(serviceId, orderId) {
    let quantity = Number(document.getElementById(`quantity-${serviceId}`).value)
    if (!Number.isInteger(quantity) || quantity < 1 || quantity > 99) {
        alert("Số lượng không hợp lệ!")
        return
    }
    fetch('/api/customer/services/order/add_service_to_cart', {
        method: 'post',
        body: JSON.stringify({
            'service_id': serviceId,
            'order_id': orderId,
            'quantity': quantity
        }),
        headers: {
            'Content-Type': 'application/json'
        }
    }).then(res => res.json()).then(data => {
        if (data.status === 200) {
            alert(`Đã thêm vào giỏ hàng!`)
        } else {
            alert(`Hệ thống đang bị lỗi, do: ${data.err_msg}`)
        }
    })
}

function updateCartUI(data) {
    if (data.total_quantity === 0) {
        location.reload()
        return
    }
    let totalQuantity = document.getElementById("total-quantity")
    totalQuantity.innerText = data.total_quantity.toLocaleString('en')
    let totalAmount = document.getElementById("total-amount")
    totalAmount.innerText = data.total_amount.toLocaleString('en') + "đ"
}

function updateServiceQuantity(id, obj) {
    let quantity = obj.value
    if (quantity < 1) {
        quantity = obj.value = 1
    }

    fetch(`/api/customer/services/order/${id}`, {
        method: 'put',
        body: JSON.stringify({
            'quantity': quantity
        }),
        headers: {
            'Content-Type': 'application/json'
        }
    }).then(res => res.json()).then(data => {
        updateCartUI(data)
    })
}

function deleteServiceFromCart(id) {
    fetch(`/api/customer/services/order/${id}`, {
        method: 'delete'
    }).then(res => res.json()).then(data => {
        let e = document.getElementById(`cart${id}`)
        e.style.display = 'none'
        updateCartUI(data)
    })
}

function confirmOrderService() {
    if (confirm("Quý khách chắc chắn gọi những món này không?") === true) {
        fetch('/api/customer/services/order/confirm', {
            method: 'post',
            body: JSON.stringify({
                'order_id': document.getElementById("order_id").value
            }),
            headers: {
                'Content-Type': 'application/json'
            }
        }).then(res => res.json()).then(data => {
            if (data.status === 200) {
                alert(`Vui lòng chờ vài phút nhân viên sẽ phục vụ quý khách!`)
                location.reload()
            } else {
                alert(`Hệ thống đang bị lỗi, do: ${data.err_msg}`)
            }
        })
    }
}