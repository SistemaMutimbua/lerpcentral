import React from "react";

export default function NotificationCard({ notification }) {
  const colors = {
    info: "bg-blue-100 text-blue-700",
    success: "bg-green-100 text-green-700",
    warning: "bg-yellow-100 text-yellow-700",
    danger: "bg-red-100 text-red-700",
  };

  return (
    <div className={`p-4 rounded-lg mb-2 ${colors[notification.type || "info"]}`}>
      <strong>{notification.title}</strong>
      <p>{notification.message}</p>
      <small>{new Date(notification.date).toLocaleString()}</small>
    </div>
  );
}
