import React, { useEffect, useState } from "react";
import api from "../../services/api";
import DataTable from "../../components/tables/DataTable";

export default function Financeiro() {
  const [invoices, setInvoices] = useState([]);

  useEffect(() => {
    async function fetchInvoices() {
      const res = await api.get("/financeiro/invoices/");
      setInvoices(res.data);
    }
    fetchInvoices();
  }, []);

  const columns = [
    { header: "Aluno", accessor: "aluno_nome" },
    { header: "Tipo", accessor: "tipo" },
    { header: "Referência", accessor: "referencia" },
    { header: "Valor", accessor: "valor" },
    { header: "Status", accessor: "status" },
  ];

  return (
    <div className="p-6">
      <h1 className="text-xl font-bold mb-4">Financeiro</h1>
      <DataTable columns={columns} data={invoices} />
    </div>
  );
}
