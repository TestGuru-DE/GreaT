// Barrierefreiheit: Rahmen für modale Dialoge (role=dialog, aria-modal, Fokusfalle,
// Escape, Fokus-Rückgabe). Das Overlay bleibt beim Aufrufer.
import { useRef } from "react";
import type { HTMLAttributes, ReactNode } from "react";
import { useModalDialog } from "../../hooks/useModalDialog";

interface Props extends HTMLAttributes<HTMLDivElement> {
  /** Escape schließt den Dialog über diese Funktion (ohne: Escape wirkt nicht) */
  onClose?: () => void;
  role?: "dialog" | "alertdialog";
  children: ReactNode;
}

export default function ModalFrame({ onClose, role = "dialog", children, ...rest }: Props) {
  const ref = useRef<HTMLDivElement>(null);
  useModalDialog(ref, onClose);
  return (
    <div ref={ref} role={role} aria-modal="true" {...rest}>
      {children}
    </div>
  );
}
