/* Spray-day check: rain and wind for the farmer's village over the next 3 days, from Open-Meteo
   (free, no key). Good spray hours: no rain now or in the next 4 hours, wind under 10 km/h, below 32 °C. */
(function () {
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  async function find() {
    const q = document.getElementById("sw-place").value.trim(), out = document.getElementById("sw-out");
    if (!q) return;
    out.innerHTML = "<p>Looking up the weather…</p>";
    try {
      const g = await fetch("https://geocoding-api.open-meteo.com/v1/search?count=5&countryCode=IN&name=" + encodeURIComponent(q)).then(r => r.json());
      const p = (g.results || [])[0];
      if (!p) { out.innerHTML = "<p>Village not found. Try the nearest town or your taluka.</p>"; return; }
      const w = await fetch(`https://api.open-meteo.com/v1/forecast?latitude=${p.latitude}&longitude=${p.longitude}&hourly=temperature_2m,precipitation_probability,precipitation,wind_speed_10m&forecast_days=3&timezone=Asia%2FKolkata`).then(r => r.json());
      const H = w.hourly, rows = [];
      for (let i = 0; i < H.time.length; i++) {
        const hr = +H.time[i].slice(11, 13); if (hr < 6 || hr > 19) continue;
        const wet = j => (H.precipitation[j] || 0) > 0.1 || (H.precipitation_probability[j] || 0) >= 40;
        const rainSoon = [0, 1, 2, 3, 4].some(d => i + d < H.time.length && wet(i + d));
        const ok = !rainSoon && H.wind_speed_10m[i] < 10 && H.temperature_2m[i] < 32;
        rows.push({ t: H.time[i], ok, wind: H.wind_speed_10m[i], rain: H.precipitation_probability[i], temp: H.temperature_2m[i] });
      }
      const days = {};
      rows.forEach(r => (days[r.t.slice(0, 10)] = days[r.t.slice(0, 10)] || []).push(r));
      out.innerHTML = `<p><b>${esc(p.name)}${p.admin2 ? ", " + esc(p.admin2) : ""}${p.admin1 ? ", " + esc(p.admin1) : ""}</b></p>` +
        Object.entries(days).map(([d, rs]) => {
          const good = rs.filter(r => r.ok).map(r => r.t.slice(11, 16));
          return `<div class="cal-stage${good.length ? " now" : ""}"><h3>${new Date(d + "T00:00").toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "short" })}</h3>
            <p>${good.length ? "Good hours to spray: " + good.join(", ") : "No good spray hours: rain, wind or heat."}</p>
            <p class="cal-when">Wind up to ${Math.round(Math.max(...rs.map(r => r.wind)))} km/h · rain chance up to ${Math.max(...rs.map(r => r.rain || 0))}% · up to ${Math.round(Math.max(...rs.map(r => r.temp)))} °C</p></div>`;
        }).join("") + `<p class="note">Forecast from Open-Meteo. Check the sky before you spray, and follow the label.</p>`;
    } catch (e) { out.innerHTML = "<p>The weather service did not answer. Please try again in a minute.</p>"; }
  }
  window.khSprayWeather = find;
})();
