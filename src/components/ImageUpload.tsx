import { useRef, useState } from 'react';
import { uploadApi } from '../services/api';

interface ImageUploadProps {
  value: string;
  onChange: (url: string) => void;
}

/**
 * Поле выбора изображения:
 * — загрузка файла с устройства (POST /api/uploads/image), результат — URL /api/uploads/image/...
 * — либо ручной ввод URL-адреса картинки.
 */
export default function ImageUpload({ value, onChange }: ImageUploadProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleFile = async (file: File | undefined) => {
    if (!file) return;
    setBusy(true);
    setError(null);
    const res = await uploadApi.uploadImage(file);
    setBusy(false);
    if (res.success) {
      onChange(res.data.url);
    } else {
      setError(res.message || 'Не удалось загрузить изображение');
    }
  };

  return (
    <div>
      <div className="flex items-center gap-3">
        <input
          ref={inputRef}
          type="file"
          accept="image/*"
          className="hidden"
          onChange={(e) => handleFile(e.target.files?.[0])}
        />
        <button
          type="button"
          onClick={() => inputRef.current?.click()}
          disabled={busy}
          className="px-4 py-2 bg-orange-100 text-orange-700 rounded-lg hover:bg-orange-200 transition-colors text-sm font-medium disabled:opacity-50"
        >
          {busy ? 'Загрузка...' : 'Загрузить с устройства'}
        </button>
        {value && (
          <button
            type="button"
            onClick={() => onChange('')}
            className="px-3 py-2 bg-gray-100 text-gray-600 rounded-lg hover:bg-gray-200 transition-colors text-sm"
          >
            Убрать
          </button>
        )}
      </div>

      <input
        type="text"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="mt-2 w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500 text-sm"
        placeholder="или вставьте прямую ссылку на изображение (https://.../foto.jpg)"
      />

      {error && <p className="text-red-500 text-sm mt-1">{error}</p>}

      {value && (
        <img
          src={value}
          alt="Предпросмотр"
          className="mt-2 h-32 rounded-lg border border-gray-200 object-cover"
          onError={(e) => {
            (e.currentTarget as HTMLImageElement).style.display = 'none';
          }}
        />
      )}
    </div>
  );
}
