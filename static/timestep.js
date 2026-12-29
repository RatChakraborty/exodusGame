export const TICK_INTERVAL = 1000 / 60;

// The server rejects more ticks than this in one request (MAX_TICKS_PER_UPDATE).
export const MAX_TICKS = 15;


// Work out how many ticks are due since lastTime. Always run at least one.
// Returns the time those ticks cover up to, for the next call.
export function getDueTicks(lastTime, now) {
    const due = Math.max(1, Math.floor((now - lastTime) / TICK_INTERVAL));

    if (due > MAX_TICKS) {
        // Too far behind, so drop the missed time instead of catching up.
        return {ticks: MAX_TICKS, time: now};
    }

    return {ticks: due, time: lastTime + due * TICK_INTERVAL};
}
