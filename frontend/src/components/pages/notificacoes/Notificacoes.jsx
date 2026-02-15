import React from "react";
import { useNotifications } from "../../context/NotificationContext";
import NotificationCard from "../../components/notifications/NotificationCard";

export default function Notificacoes() {
  const { notifications } = useNotifications();

  return (
    <div className="p-6">
      <h1 className="text-xl font-bold mb-4">Notificações</h1>
      {notifications.length === 0 ? (
        <p>Nenhuma notificação.</p>
      ) : (
        notifications.map((n, i) => <NotificationCard key={i} notification={n} />)
      )}
    </div>
  );
}
