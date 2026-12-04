import React, { useState } from "react";
import { UploadCloud, CheckCircle2, Loader2, FileText, AlertCircle } from "lucide-react";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Persona } from "@/lib/types";
import { uploadDocument } from "@/lib/api";

interface DocumentUploadModalProps {
  isOpen: boolean;
  onClose: () => void;
  currentPersona: Persona;
}

export function DocumentUploadModal({
  isOpen,
  onClose,
  currentPersona,
}: DocumentUploadModalProps) {
  const [title, setTitle] = useState("Updated Extended Warranty Policy");
  const [content, setContent] = useState(
    "Customers can extend hardware warranty coverage up to 3 years from purchase date. " +
    "Extended warranty covers accidental screen cracks, battery wear replacement below 80% health, " +
    "and complimentary expedited shipping for repairs. Replacement claims under extended warranty " +
    "are processed within 24 hours without deductible."
  );
  const [isUploading, setIsUploading] = useState(false);
  const [result, setResult] = useState<any | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !content.trim()) return;

    setIsUploading(true);
    setError(null);
    setResult(null);

    try {
      const res = await uploadDocument(title, content, currentPersona);
      setResult(res);
    } catch (err: any) {
      setError(err.message || "Failed to ingest document");
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <Dialog open={isOpen} onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2 text-base">
            <UploadCloud className="w-5 h-5 text-primary" />
            Ingest Knowledge Base Document
          </DialogTitle>
          <DialogDescription className="text-xs">
            Test atomic re-indexing: Computes SHA-256 chunk hashes, embeds modified chunks with local fastembed, and atomically flips the tenant active version.
          </DialogDescription>
        </DialogHeader>

        {result ? (
          <div className="space-y-4 py-2">
            <div className="p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-900 dark:text-emerald-300 text-xs space-y-2">
              <div className="flex items-center gap-2 font-semibold text-sm">
                <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                Atomic Ingestion Complete!
              </div>
              <p className="text-[11px] leading-relaxed">{result.message}</p>
              <div className="grid grid-cols-2 gap-2 pt-2 border-t border-emerald-500/20 font-mono text-[11px]">
                <div>Active Version: <strong>{result.active_version}</strong></div>
                <div>Chunks Created: <strong>{result.chunks_created}</strong></div>
                <div>Reused Embeddings: <strong>{result.reused_embeddings}</strong></div>
                <div>New Embeddings: <strong>{result.new_embeddings}</strong></div>
              </div>
            </div>
            <div className="flex justify-end">
              <Button size="sm" onClick={onClose} className="text-xs">
                Close
              </Button>
            </div>
          </div>
        ) : (
          <form onSubmit={handleUpload} className="space-y-3 pt-2">
            {error && (
              <div className="p-2.5 rounded bg-destructive/10 text-destructive text-xs flex items-center gap-2">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            <div className="space-y-1">
              <label className="text-xs font-medium text-foreground">Document Title:</label>
              <Input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g. Return Policy 2026"
                className="text-xs h-8"
                required
              />
            </div>

            <div className="space-y-1">
              <label className="text-xs font-medium text-foreground">Policy Text Content:</label>
              <textarea
                value={content}
                onChange={(e) => setContent(e.target.value)}
                rows={5}
                className="w-full rounded-md border border-input bg-background p-2.5 text-xs text-foreground shadow-sm focus:outline-none focus:ring-1 focus:ring-ring"
                required
              />
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <Button type="button" variant="outline" size="sm" onClick={onClose} className="text-xs">
                Cancel
              </Button>
              <Button type="submit" size="sm" disabled={isUploading} className="text-xs">
                {isUploading ? (
                  <>
                    <Loader2 className="w-3.5 h-3.5 animate-spin mr-1.5" /> Re-indexing...
                  </>
                ) : (
                  <>
                    <UploadCloud className="w-3.5 h-3.5 mr-1.5" /> Start Atomic Ingest
                  </>
                )}
              </Button>
            </div>
          </form>
        )}
      </DialogContent>
    </Dialog>
  );
}
