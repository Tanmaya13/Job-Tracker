import { useEffect, useState, type FormEvent } from "react";
import { Modal } from "react-bootstrap";
import { Link, useNavigate } from "react-router";
import { api, errorMessage } from "../api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { offerFollowUpAfterCreate } from "../followUp";
import type { ApplicationCreated, Page } from "../types";
import FormField from "./FormField";

// The "+ New" box: just a company and a role. "More details" opens the full form.
export default function QuickAddModal({ show, onClose }: { show: boolean; onClose: () => void }) {
  const navigate = useNavigate();
  const { refreshMe } = useAuth();
  const { showToast } = useToast();

  const [company, setCompany] = useState("");
  const [role, setRole] = useState("");
  const [companyNames, setCompanyNames] = useState<string[]>([]);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  // Existing company names fill the suggestion list each time the box opens.
  useEffect(() => {
    if (!show) return;
    api
      .post<Page<{ id: number; name: string }>>("company/list", { page_size: 200, order_by: "name" })
      .then((page) => setCompanyNames(page.results.map((c) => c.name)))
      .catch(() => setCompanyNames([])); // suggestions are optional
  }, [show]);

  function close() {
    setCompany("");
    setRole("");
    setError("");
    onClose();
  }

  async function save(event: FormEvent) {
    event.preventDefault();
    if (saving) return;
    if (!company.trim() || !role.trim()) {
      setError("Company and role are required.");
      return;
    }
    setSaving(true);
    setError("");
    try {
      const result = await api.post<ApplicationCreated>("application", {
        company_name: company.trim(),
        role_title: role.trim(),
      });
      close();
      navigate(`/applications/${result.data.id}`);
      offerFollowUpAfterCreate(showToast, navigate, refreshMe, result);
    } catch (e) {
      setError(errorMessage(e));
    }
    setSaving(false);
  }

  return (
    <Modal show={show} onHide={saving ? undefined : close} centered>
      <form onSubmit={save} noValidate>
        <Modal.Header closeButton>
          <Modal.Title as="h2" className="h5">
            Add application
          </Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <FormField label="Company" name="quick-company">
            <input
              id="quick-company"
              className="form-control"
              list="quick-company-list"
              autoComplete="off"
              autoFocus
              required
              value={company}
              onChange={(e) => setCompany(e.target.value)}
            />
            <datalist id="quick-company-list">
              {companyNames.map((name) => (
                <option key={name} value={name} />
              ))}
            </datalist>
          </FormField>
          <FormField label="Role" name="quick-role">
            <input
              id="quick-role"
              className="form-control"
              required
              value={role}
              onChange={(e) => setRole(e.target.value)}
            />
          </FormField>
          {error && (
            <div className="text-danger mb-2" role="alert">
              {error}
            </div>
          )}
          <Link to="/applications/new" onClick={close}>
            More details
          </Link>
        </Modal.Body>
        <Modal.Footer>
          <button type="button" className="btn btn-outline-secondary" disabled={saving} onClick={close}>
            Cancel
          </button>
          <button type="submit" className="btn btn-primary" disabled={saving}>
            Save
          </button>
        </Modal.Footer>
      </form>
    </Modal>
  );
}
