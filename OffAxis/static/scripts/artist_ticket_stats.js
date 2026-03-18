document.addEventListener("DOMContentLoaded", () => {
  const dataNode = document.getElementById("ticket-stats-data");
  if (!dataNode) return;

  let charts = [];
  try {
    charts = JSON.parse(dataNode.textContent || "[]");
  } catch (error) {
    console.error("Failed to parse ticket stats data", error);
    return;
  }

  charts.forEach((chartData) => {
    const canvas = document.getElementById(`ticket-chart-${chartData.gig_id}`);
    if (!canvas) return;

    new Chart(canvas, {
      type: "bar",
      data: {
        labels: chartData.labels,
        datasets: [
          {
            label: "Tickets sold",
            data: chartData.values,
            backgroundColor: "rgba(24, 146, 190, 0.8)",
            borderColor: "rgba(26, 178, 233, 1)",
            borderWidth: 1,
            maxBarThickness: 14,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        parsing: false,
        normalized: true,
        plugins: {
          legend: { display: false },
        },
        scales: {
          x: {
            ticks: {
              color: "#ffffff",
              maxTicksLimit: 6,
            },
            grid: {
              display: false,
            },
          },
          y: {
            beginAtZero: true,
            ticks: {
              precision: 0,
              color: "#ffffff",
              stepSize: 1,
            },
            grid: {
              color: "rgba(255, 255, 255, 0.15)",
            },
          },
        },
      },
    });
  });
});
