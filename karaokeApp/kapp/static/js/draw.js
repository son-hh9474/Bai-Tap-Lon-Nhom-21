function drawChart(data, labels, title, type = 'line', idCtx = 'myChart'){
    const ctx = document.getElementById(idCtx)

    let colors = []
    for (let i = 0; i < data.length; i++){
        colors.push(`rgb(${parseInt(Math.random()*255)}, ${parseInt(Math.random()*255)}, ${parseInt(Math.random()*255)})`)
    }

    new Chart(ctx, {
        type: type,
        data: {
          labels: labels,
          datasets: [{
            label: title,
            data: data,
            borderWidth: 2,
            backgroundColor: colors,
            fill: true
          }]
        },
        options: {
          scales: {
            y: {
              beginAtZero: true
            }
          }
        }
      });


}