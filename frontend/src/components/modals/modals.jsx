import React from "react";

export default function Button({
  children,
  onClick,
  type = "button",
  className = "",
  disabled = false,
  variant = "primary", // primary, success, danger, secondary
  size = "md",         // sm, md, lg
  iconLeft,
  iconRight
}) {
  const colors = {
    primary: "bg-blue-900 hover:bg-blue-800 text-white disabled:bg-gray-400",
    success: "bg-green-600 hover:bg-green-500 text-white disabled:bg-gray-400",
    danger: "bg-red-600 hover:bg-red-500 text-white disabled:bg-gray-400",
    secondary: "bg-gray-200 hover:bg-gray-300 text-gray-700 disabled:bg-gray-200"
  };

  const sizes = {
    sm: "px-3 py-1 text-sm",
    md: "px-4 py-2 text-base",
    lg: "px-5 py-3 text-lg"
  };

  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      className={`
        inline-flex items-center justify-center rounded-xl font-semibold transition-colors duration-200
        shadow-sm hover:shadow-md focus:outline-none focus:ring-2 focus:ring-offset-1 focus:ring-${variant === 'primary' ? 'blue' : variant === 'success' ? 'green' : variant === 'danger' ? 'red' : 'gray'}-400
        ${colors[variant]} ${sizes[size]} ${className}
      `}
    >
      {iconLeft && <span className="mr-2">{iconLeft}</span>}
      {children}
      {iconRight && <span className="ml-2">{iconRight}</span>}
    </button>
  );
}
