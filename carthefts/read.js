// Read the theft records into plain numbers: minutes since 1 January 2014, and metres from the south-west corner.
export const DAY = 1440,
  WEEK = 7 * DAY,
  ORIGIN = { lon: -74.26, lat: 40.49 };
const ZERO = Date.UTC(2014, 0, 1) / 60000,
  EAST = Math.cos((40.71 * Math.PI) / 180) * 111320;

const minutes = (s) => (s ? Date.parse(s.replace(" ", "T") + "Z") / 60000 - ZERO : null);

export function parse(csv) {
  return csv
    .trim()
    .split("\n")
    .slice(1)
    .map((line) => {
      const [a, b, lon, lat, place] = line.split(","),
        start = minutes(a),
        end = minutes(b);
      return {
        start,
        end: end ?? start, // no second time means the owner knew when it went
        x: Math.round((lon - ORIGIN.lon) * EAST),
        y: Math.round((lat - ORIGIN.lat) * 110950),
        place: place || "unknown",
      };
    });
}
export const middle = (t) => (t.start + t.end) / 2;
