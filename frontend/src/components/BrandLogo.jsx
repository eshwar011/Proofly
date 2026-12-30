import React from "react";

export function BrandLogo({ size = 34, showWordmark = true, subtitle = false }) {
  return (
    <div className="flex items-center gap-2.5 select-none">
      <svg
        width={size}
        height={size}
        viewBox="0 0 40 40"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="shrink-0 drop-shadow-sm"
      >
        <defs>
          <linearGradient id="pf-shield" x1="4" y1="2" x2="36" y2="38" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#FFFFFF" />
            <stop offset="42%" stopColor="#DFE3EE" />
            <stop offset="100%" stopColor="#A9B1C6" />
          </linearGradient>
          <linearGradient id="pf-facet" x1="12" y1="8" x2="30" y2="32" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#8B75CF" />
            <stop offset="100%" stopColor="#483680" />
          </linearGradient>
        </defs>
        <path
          d="M20 3L34 8.2V19.6C34 27.9 27.9 34.4 20 37.2C12.1 34.4 6 27.9 6 19.6V8.2L20 3Z"
          fill="url(#pf-shield)"
          stroke="#7A8298"
          strokeWidth="1.2"
          strokeOpacity="0.45"
        />
        <path
          d="M20 6.8L30.2 10.6V19.4C30.2 25.6 25.8 30.6 20 33C14.2 30.6 9.8 25.6 9.8 19.4V10.6L20 6.8Z"
          fill="#171A24"
        />
        <path
          d="M20 9.8L27.5 12.7V19.1C27.5 23.6 24.4 27.2 20 29.1V9.8Z"
          fill="url(#pf-facet)"
          opacity="0.88"
        />
        <path
          d="M15.1 20.1L18.5 23.4L25.4 16.3"
          stroke="#F8F9FC"
          strokeWidth="2.4"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
      {showWordmark && (
        <div className="leading-tight">
          <div className="font-extrabold tracking-[0.14em] text-[15px] text-silver-900 dark:text-silver-50">
            PROOFLY
          </div>
          {subtitle && (
            <div className="text-[10px] font-medium tracking-wide text-silver-500 dark:text-silver-400">
              Authenticity Platform
            </div>
          )}
        </div>
      )}
    </div>
  );
}
