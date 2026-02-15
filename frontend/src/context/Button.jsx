import React from "react";

export default function Button({ children, onClick, type = "button", className = "", disabled = false }) {
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      className={`px-4 py-2 rounded-lg font-semibold transition-colors duration-200 
                  bg-blue-600 hover:bg-blue-700 text-white disabled:bg-gray-400 ${className}`}
    >
      {children}
    </button>
  );
}
