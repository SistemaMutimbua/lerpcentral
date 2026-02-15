// src/pages/Dashboard.jsx
import { useEffect, useState } from "react";
import { fetchInvoices, fetchAlerts } from "../api/centralApi";
import { Card } from "@/components/ui/card";

export default function Dashboard() {
  const [invoices, setInvoices] = useState([]);
  const [alerts, setAlerts] = useState([]);

  useEffect(() => {
    fetchInvoices().then(res => setInvoices(res.data));
    fetchAlerts().then(res => setAlerts(res.data));
  }, []);

  const total = invoices.reduce((acc, inv) => acc + parseFloat(inv.total), 0);

  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-6">Painel Central LERP</h1>
      <div className="grid grid-cols-3 gap-4 mb-6">
        <Card>Total Entradas: {total} MT</Card>
        <Card>Faturas Pendentes: {invoices.filter(inv => !inv.paid).length}</Card>
        <Card>Alertas de Licença: {alerts.length}</Card>
      </div>
      {/* Aqui você pode adicionar gráficos e logs */}
    </div>
  );
}
