import React, { useEffect, useState } from "react";
import DataTable from "../../components/tables/DataTable";
import api from "../../services/api";
import Button from "../../components/buttons/Button";

export default function Alunos() {
  const [alunos, setAlunos] = useState([]);

  useEffect(() => {
    async function fetchAlunos() {
      const res = await api.get("/alunos/");
      setAlunos(res.data);
    }
    fetchAlunos();
  }, []);

  const columns = [
    { header: "Código", accessor: "codigo" },
    { header: "Nome", accessor: "nome" },
    { header: "Sobrenome", accessor: "sobrenome" },
    { header: "Classe", accessor: "classe_pretendida" },
    { header: "Turno", accessor: "turno" },
    {
      header: "Ações",
      accessor: "acoes",
      render: (row) => (
        <Button onClick={() => alert(`Visualizando ${row.nome}`)}>Visualizar</Button>
      ),
    },
  ];

  return (
    <div className="p-6">
      <h1 className="text-xl font-bold mb-4">Alunos</h1>
      <DataTable columns={columns} data={alunos} />
    </div>
  );
}
