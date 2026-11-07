import React, { useState } from 'react';
import { DatasetDetail } from '../../types/dataset';
import { updateDatasetMapping } from '../../services/api';
import { Check, Sliders, X } from 'lucide-react';

interface CanonicalMappingModalProps {
  dataset: DatasetDetail;
  isOpen: boolean;
  onClose: () => void;
  onUpdated: (updated: DatasetDetail) => void;
}

export const CanonicalMappingModal: React.FC<CanonicalMappingModalProps> = ({
  dataset,
  isOpen,
  onClose,
  onUpdated,
}) => {
  const [currency, setCurrency] = useState(dataset.base_currency || 'INR');
  const [mapping, setMapping] = useState<Record<string, string | null>>(() => {
    const initial: Record<string, string | null> = {};
    if (dataset.canonical_mapping) {
      for (const [role, val] of Object.entries(dataset.canonical_mapping)) {
        initial[role] = val.column_name || null;
      }
    }
    return initial;
  });
  const [isSaving, setIsSaving] = useState(false);

  if (!isOpen) return null;

  const roles = [
    { key: 'spend_amount', label: 'Spend Amount *', desc: 'Transaction monetary value' },
    { key: 'po_date', label: 'PO / Invoice Date *', desc: 'Order or billing timestamp' },
    { key: 'supplier', label: 'Supplier / Vendor *', desc: 'Vendor identifier or legal name' },
    { key: 'category', label: 'Spend Category', desc: 'Level 1/2 taxonomy classification' },
    { key: 'item', label: 'Item / SKU ID', desc: 'Part number or material identifier (for PVM)' },
    { key: 'quantity', label: 'Quantity', desc: 'Billed or ordered units (for PVM)' },
    { key: 'unit_price', label: 'Unit Price', desc: 'Price per unit of measure (for PVM)' },
    { key: 'contract', label: 'Contract Flag / ID', desc: 'Contracted spend indicator' },
    { key: 'payment_terms', label: 'Payment Terms', desc: 'e.g. Net 30, Net 60' },
  ];

  const availableCols = dataset.columns_metadata.map((c) => c.name);

  const handleSave = async () => {
    setIsSaving(true);
    try {
      const updated = await updateDatasetMapping(dataset.id, mapping, currency);
      onUpdated(updated);
      onClose();
    } catch (e) {
      console.error('Failed to update mapping:', e);
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 animate-fadeIn">
      <div className="bg-slate-900 border border-slate-700/80 rounded-2xl w-full max-w-2xl max-h-[85vh] flex flex-col shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between p-5 border-b border-slate-800 bg-slate-950/50">
          <div className="flex items-center gap-2.5">
            <div className="p-2 bg-indigo-500/10 rounded-lg text-indigo-400">
              <Sliders className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-white">Canonical Spend Schema Mapping</h2>
              <p className="text-xs text-slate-400">Verify column assignments to enable diagnostic & prescriptive capabilities</p>
            </div>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-white transition-colors">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Body */}
        <div className="p-5 overflow-y-auto space-y-4">
          {/* Currency Selector */}
          <div className="flex items-center justify-between p-3 rounded-xl bg-slate-950/50 border border-slate-800 text-xs">
            <div>
              <span className="font-semibold text-white block">Reporting Currency</span>
              <span className="text-slate-400">Base financial formatting for charts and KPI cards</span>
            </div>
            <select
              value={currency}
              onChange={(e) => setCurrency(e.target.value)}
              className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-1.5 text-white font-medium focus:ring-1 focus:ring-indigo-500 outline-none"
            >
              <option value="INR">INR (₹ - Lakhs / Crores)</option>
              <option value="USD">USD ($ - Millions / Thousands)</option>
              <option value="EUR">EUR (€)</option>
            </select>
          </div>

          {/* Role Mappings */}
          <div className="space-y-3">
            {roles.map((r) => {
              const selectedCol = mapping[r.key] || '';
              return (
                <div
                  key={r.key}
                  className="flex items-center justify-between gap-4 p-3 rounded-xl bg-slate-950/40 border border-slate-800/80 text-xs"
                >
                  <div className="max-w-[50%]">
                    <span className="font-semibold text-slate-200 block">{r.label}</span>
                    <span className="text-slate-500 text-[11px]">{r.desc}</span>
                  </div>

                  <select
                    value={selectedCol}
                    onChange={(e) =>
                      setMapping((prev) => ({
                        ...prev,
                        [r.key]: e.target.value ? e.target.value : null,
                      }))
                    }
                    className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-1.5 text-white focus:ring-1 focus:ring-indigo-500 outline-none min-w-[200px]"
                  >
                    <option value="">-- Unmapped --</option>
                    {availableCols.map((c) => (
                      <option key={c} value={c}>
                        {c}
                      </option>
                    ))}
                  </select>
                </div>
              );
            })}
          </div>
        </div>

        {/* Footer */}
        <div className="p-4 border-t border-slate-800 bg-slate-950/50 flex items-center justify-end gap-3">
          <button
            onClick={onClose}
            className="px-4 py-2 text-xs font-semibold text-slate-400 hover:text-white transition-colors"
          >
            Cancel
          </button>
          <button
            onClick={handleSave}
            disabled={isSaving}
            className="px-5 py-2 text-xs font-semibold bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg transition-colors flex items-center gap-1.5 shadow-lg shadow-indigo-900/30"
          >
            {isSaving ? (
              'Saving...'
            ) : (
              <>
                <Check className="w-4 h-4" /> Confirm & Apply Mappings
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
};
