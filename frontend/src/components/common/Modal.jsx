import { useEffect, useId, useRef } from "react";
import { X } from "lucide-react";

const FOCUSABLE_SELECTOR =
  'a[href], button:not([disabled]), textarea:not([disabled]), input:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])';

export default function Modal({
  open,
  isOpen,
  onClose,
  title,
  children,
  maxWidth,
}) {
  const isVisible = Boolean(open ?? isOpen);
  const panelRef = useRef(null);
  const previouslyFocusedElementRef = useRef(null);
  const titleId = useId();

  useEffect(() => {
    if (!isVisible) return;

    // Capture the element that had focus before the modal opened
    previouslyFocusedElementRef.current =
      document.activeElement instanceof HTMLElement
        ? document.activeElement
        : null;

    // Move focus into the modal panel or its first focusable element
    const timeoutId = setTimeout(() => {
      if (!panelRef.current) return;
      const focusables = panelRef.current.querySelectorAll(FOCUSABLE_SELECTOR);
      if (focusables.length > 0) {
        focusables[0].focus();
      } else {
        panelRef.current.focus();
      }
    }, 20);

    function onKeyDown(e) {
      if (e.key === "Escape") {
        e.stopPropagation();
        onClose();
        return;
      }

      if (e.key === "Tab") {
        if (!panelRef.current) return;
        const focusables = Array.from(
          panelRef.current.querySelectorAll(FOCUSABLE_SELECTOR)
        ).filter((el) => el.offsetParent !== null || el === document.activeElement);

        if (focusables.length === 0) {
          e.preventDefault();
          panelRef.current.focus();
          return;
        }

        const firstElement = focusables[0];
        const lastElement = focusables[focusables.length - 1];

        if (e.shiftKey) {
          // Shift + Tab
          if (
            document.activeElement === firstElement ||
            !panelRef.current.contains(document.activeElement)
          ) {
            e.preventDefault();
            lastElement.focus();
          }
        } else {
          // Tab
          if (
            document.activeElement === lastElement ||
            !panelRef.current.contains(document.activeElement)
          ) {
            e.preventDefault();
            firstElement.focus();
          }
        }
      }
    }

    window.addEventListener("keydown", onKeyDown);

    return () => {
      clearTimeout(timeoutId);
      window.removeEventListener("keydown", onKeyDown);

      // Restore focus to the triggering element if it is still attached to the DOM
      const prevElement = previouslyFocusedElementRef.current;
      if (prevElement && typeof prevElement.focus === "function") {
        if (document.body.contains(prevElement)) {
          setTimeout(() => {
            try {
              prevElement.focus();
            } catch {
              // Ignore if element cannot be focused
            }
          }, 0);
        }
      }
    };
  }, [isVisible, onClose]);

  if (!isVisible) return null;

  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby={titleId}
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        className="modal-panel"
        ref={panelRef}
        tabIndex={-1}
        style={maxWidth ? { maxWidth } : undefined}
      >
        <div className="modal-header">
          <h2 id={titleId} style={{ fontSize: "1.1rem", fontWeight: 700, margin: 0 }}>
            {title}
          </h2>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={onClose}
            aria-label="Close modal"
          >
            <X size={16} />
            <span>Close</span>
          </button>
        </div>
        <div className="modal-body">{children}</div>
      </div>
    </div>
  );
}
