// The files the chat accepts and a helper that reads one for the request.

/** PNG, JPEG and WebP images, and PDF files. */
export const ACCEPTED_TYPES = ["image/png", "image/jpeg", "image/webp", "application/pdf"];

/** The largest file the chat accepts, 5 MB. */
export const MAX_FILE_BYTES = 5 * 1024 * 1024;

export function isImage(type: string): boolean {
  return type.startsWith("image/");
}

/** Reads a file as a data URL, such as data:image/png;base64,iVBOR... */
export function readAsDataUrl(file: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result));
    reader.onerror = () => reject(reader.error ?? new Error("the file could not be read"));
    reader.readAsDataURL(file);
  });
}
