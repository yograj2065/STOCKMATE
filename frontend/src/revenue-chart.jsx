import React, { useMemo } from "react";
import {
  AreaChart,
  Area,
  ResponsiveContainer,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from "recharts";
import { fmt } from "./ui";

export default function RevenueChart({ data, currency, range }) {
  const series = useMemo(() => {
    const values = new Map(data.map((d) => [d.created_at__date, Number(d.total)]));
    const result = [];
    let cursor = new Date(range.start + "T12:00:00"),
      end = new Date(range.end + "T12:00:00");
    for (let i = 0; cursor <= end && i < 366; i++, cursor.setDate(cursor.getDate() + 1)) {
      const key = `${cursor.getFullYear()}-${String(cursor.getMonth() + 1).padStart(2, "0")}-${String(cursor.getDate()).padStart(2, "0")}`;
      result.push({
        label: cursor.toLocaleDateString("en-GB", { day: "numeric", month: "short" }),
        value: values.get(key) || 0,
      });
    }
    return result;
  }, [data, range]);
  return (
    <div className="chart-wrap" style={{ height: 240 }}>
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={series} margin={{ top: 12, right: 12, left: 4, bottom: 0 }}>
          <defs>
            <linearGradient id="revenueFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#3da18d" stopOpacity={0.3} />
              <stop offset="100%" stopColor="#3da18d" stopOpacity={0.02} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="#e4ebe7" strokeDasharray="4 4" vertical={false} />
          <XAxis dataKey="label" tick={{ fontSize: 11, fill: "#64766f" }} minTickGap={24} />
          <YAxis tick={{ fontSize: 11, fill: "#64766f" }} width={54} />
          <Tooltip formatter={(value) => [currency + " " + fmt(value), "Revenue"]} />
          <Area
            type="monotone"
            dataKey="value"
            stroke="#24846f"
            strokeWidth={3}
            fill="url(#revenueFill)"
            isAnimationActive={false}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
