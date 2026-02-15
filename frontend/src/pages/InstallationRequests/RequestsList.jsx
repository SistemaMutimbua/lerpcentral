// src/pages/InstallationRequests/RequestsList.jsx
import { useEffect, useState } from "react";
import { fetchInstallationRequests, approveRequest, rejectRequest } from "../../api/centralApi";

export default function RequestsList() {
  const [requests, setRequests] = useState([]);

  useEffect(() => {
    fetchInstallationRequests().then(res => setRequests(res.data));
  }, []);

  const handleApprove = (id) => approveRequest(id).then(() => window.location.reload());
  const handleReject = (id) => rejectRequest(id).then(() => window.location.reload());

  return (
    <div className="p-4">
      {requests.map(req => (
        <div key={req.id} className="p-4 border mb-2 rounded flex justify-between items-center">
          <span>{req.school_name} ({req.status})</span>
          <div>
            <button className="bg-green-500 text-white px-3 py-1 mr-2 rounded" onClick={() => handleApprove(req.id)}>Aprovar</button>
            <button className="bg-red-500 text-white px-3 py-1 rounded" onClick={() => handleReject(req.id)}>Rejeitar</button>
          </div>
        </div>
      ))}
    </div>
  );
}
