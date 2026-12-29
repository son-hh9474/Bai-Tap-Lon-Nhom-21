function showMore(pageSize) {
    const hidden = document.querySelectorAll(".order-item.d-none");

    for (let i = 0; i < pageSize && i < hidden.length; i++)
        hidden[i].classList.remove("d-none");

    if (hidden.length <= pageSize)
        document.getElementById("loadMoreBtn").classList.add("d-none");
}