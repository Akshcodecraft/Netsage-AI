async function initReviewList() {
  const tbody = document.getElementById("review-rows");
  try {
    const reviews = await NetSageAPI.listReviews();
    if (reviews.length === 0) {
      tbody.innerHTML = `<tr><td colspan="6">No reviews logged yet.</td></tr>`;
      return;
    }
    tbody.innerHTML = reviews
      .map(
        (r) => `<tr>
          <td>${r.id}</td>
          <td>${r.diagnosis_id}</td>
          <td><span class="badge ${r.decision}">${r.decision}</span></td>
          <td>${r.reviewer}</td>
          <td>${r.reason || "—"}</td>
          <td>${new Date(r.created_at).toLocaleString()}</td>
        </tr>`
      )
      .join("");
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="6">Error: ${err.message}</td></tr>`;
  }
}

document.addEventListener("DOMContentLoaded", initReviewList);
