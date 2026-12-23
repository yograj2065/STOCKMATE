import React from "react";

const paths = {
  grid: (
    <>
      <rect x="3" y="3" width="8" height="8" rx="2" />
      <rect x="13" y="3" width="8" height="8" rx="2" />
      <rect x="3" y="13" width="8" height="8" rx="2" />
      <rect x="13" y="13" width="8" height="8" rx="2" />
    </>
  ),
  box: (
    <>
      <path d="m12 3 9 5-9 5-9-5 9-5Z" />
      <path d="M3 8v9l9 5 9-5V8M12 13v9M7.5 5.5l9 5" />
    </>
  ),
  bill: (
    <>
      <path d="M6 3h12v18l-3-2-3 2-3-2-3 2V3Z" />
      <path d="M9 8h6M9 12h6M9 16h3" />
    </>
  ),
  truck: (
    <>
      <path d="M2 6h12v11H2zM14 10h4l4 4v3h-8" />
      <circle cx="6" cy="18" r="2" />
      <circle cx="18" cy="18" r="2" />
    </>
  ),
  users: (
    <>
      <circle cx="9" cy="8" r="3" />
      <path d="M3 20v-2a6 6 0 0 1 12 0v2M16 5a3 3 0 0 1 0 6M18 14a5 5 0 0 1 3 5v1" />
    </>
  ),
  chart: (
    <>
      <path d="M3 3v18h18M7 16l4-5 4 2 6-8" />
    </>
  ),
  history: (
    <>
      <path d="M3 12a9 9 0 1 0 3-7L3 8M3 3v5h5M12 7v5l3 2" />
    </>
  ),
  settings: (
    <>
      <path d="M12 3l2 3 4-.2 1 3.5 3 2-2 3.4.2 3.8-3.6 1-2.6 2.5-3.5-1.6-3.8.4-1.5-3.5L3 14l1.7-3.5-.2-3.8L8 5.5 10 3z" />
      <circle cx="12" cy="12" r="3" />
    </>
  ),
  search: (
    <>
      <circle cx="10.5" cy="10.5" r="6.5" />
      <path d="m16 16 5 5" />
    </>
  ),
  plus: <path d="M12 4v16M4 12h16" />,
  alert: (
    <>
      <path d="M12 3 2 20h20L12 3Z" />
      <path d="M12 9v4M12 16v1" />
    </>
  ),
  wallet: (
    <>
      <rect x="3" y="5" width="18" height="15" rx="3" />
      <path d="M3 9h18M16 13h5v4h-5z" />
    </>
  ),
  arrow: <path d="M4 12h15m-6-6 6 6-6 6" />,
  logout: (
    <>
      <path d="M10 4H4v16h6M8 12h13m-5-5 5 5-5 5" />
    </>
  ),
  menu: <path d="M3 6h18M3 12h18M3 18h18" />,
  close: <path d="m5 5 14 14M19 5 5 19" />,
  tag: (
    <>
      <path d="M3 4h9l9 9-8 8-10-10V4Z" />
      <circle cx="8" cy="8" r="1" />
    </>
  ),
  store: (
    <>
      <path d="M3 10h18l-2-7H5l-2 7ZM5 10v11h14V10M9 21v-7h6v7" />
    </>
  ),
  calendar: (
    <>
      <rect x="3" y="5" width="18" height="16" rx="2" />
      <path d="M7 3v4M17 3v4M3 10h18" />
    </>
  ),
  check: <path d="m4 12 5 5L20 6" />,
  edit: (
    <>
      <path d="m4 16-1 5 5-1L21 7l-4-4L4 16ZM14 6l4 4" />
    </>
  ),
};
export function Icon({ name, size = 20, className = "" }) {
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {paths[name] || paths.box}
    </svg>
  );
}
