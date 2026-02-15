import React from "react";
import PropTypes from "prop-types";

export default function DashboardCard({ title, value, warning, icon }) {
  return (
    <div
      className={`
        p-5 rounded-2xl shadow-lg transition-transform transform 
        hover:scale-105 duration-200
        ${warning ? "bg-red-100 text-red-800" : "bg-white text-gray-900"}
        flex items-center space-x-4
      `}
    >
      {icon && (
        <div className="text-3xl flex-shrink-0">
          {icon}
        </div>
      )}
      <div>
        <h3 className="text-lg font-semibold">{title}</h3>
        <p className="text-3xl font-bold mt-1">{value}</p>
      </div>
    </div>
  );
}

// Tipagem opcional
DashboardCard.propTypes = {
  title: PropTypes.string.isRequired,
  value: PropTypes.oneOfType([PropTypes.string, PropTypes.number]).isRequired,
  warning: PropTypes.bool,
  icon: PropTypes.element,
};

DashboardCard.defaultProps = {
  warning: false,
  icon: null,
};
