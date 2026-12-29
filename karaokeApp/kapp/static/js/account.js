function showMessage(msg, type){
    const box = document.getElementById("message");
    box.innerHTML = "";

    const div = document.createElement("div")
    div.className = "alert alert-" + type;
    div.innerText = msg;
    box.appendChild(div);
}

function sendCode() {
    const email = document.getElementById("email").value.trim();
    const btn = document.getElementById("sendCodeBtn");

    if (!email) {
        showMessage("Vui lòng điền thông tin email!", "danger");
        return;
    }

    btn.disabled = true;
    btn.innerText = "Đang gửi...";

    fetch("/api/send-code", {
        method: "post",
        body: JSON.stringify({
            "email": email
        }),
        headers: {
            "Content-Type": "application/json"
        }
    }).then(res => res.json()).then(data => {
        showMessage(data.msg, data.status === 200 ? "success" : "danger");
    }).catch(() => {
        showMessage("Có lỗi kết nối, xin vui lòng thử lại!", "danger");
    }).finally(() => {
        btn.disabled = false;
        btn.innerText = "Gửi mã";
    });
}

function register() {
    const codeInput = document.getElementById("code");

    fetch("/api/register", {
        method: "post",
        body: JSON.stringify({
            "full_name": document.getElementById("full_name").value,
            "email": document.getElementById("email").value,
            "password": document.getElementById("password").value,
            "confirm": document.getElementById("confirm").value,
            "code": codeInput.value
        }),
        headers: {
            "Content-Type": "application/json"
        }
    }).then(res => res.json()).then(data => {
        if (data.status === 200) {
            window.location.href = "/login";
        } else {
            showMessage(data.msg, "danger");
            if (data.field === "code") {
                codeInput.value = "";
                codeInput.focus();
            }
        }
    }).catch(() => {
        showMessage("Có lỗi kết nối, xin vui lòng thử lại!", "danger");
    });
}