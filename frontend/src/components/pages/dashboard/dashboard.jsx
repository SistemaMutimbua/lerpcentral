import React from "react";
import { useAuth } from "../../context/AuthContext";

export default function Dashboard() {
  const { user } = useAuth();

  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-4">Bem-vindo, {user?.nome || "Usuário"}!</h1>
      <p>Selecione uma opção no menu para começar a usar o sistema.</p>
    </div>
  );
}
