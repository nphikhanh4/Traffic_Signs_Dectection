import { useEffect, useState } from 'react';
import { Progress } from '@radix-ui/react-progress';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from './ui/dialog';

interface SignResultCardProps {
  imageUrl: string;
  bbox?: number[];
  code: string;
  name: string;
  meaning?: string | null;
  actionRequired?: string | null;
  legalReference?: string | null;
  speedLimit?: number | null;
  confidence: number;
  category: 'Cấm' | 'Nguy hiểm' | 'Hiệu lệnh' | 'Chỉ dẫn';
}

const categoryStyles = {
  Cấm: { bg: 'linear-gradient(135deg, #FEE2E2 0%, #FECACA 100%)', text: '#DC2626', border: 'rgba(239, 68, 68, 0.15)' },
  'Nguy hiểm': { bg: 'linear-gradient(135deg, #FEF3C7 0%, #FDE68A 100%)', text: '#D97706', border: 'rgba(245, 158, 11, 0.15)' },
  'Hiệu lệnh': { bg: 'linear-gradient(135deg, #DBEAFE 0%, #BFDBFE 100%)', text: '#1D4ED8', border: 'rgba(37, 99, 235, 0.15)' },
  'Chỉ dẫn': { bg: 'linear-gradient(135deg, #D1FAE5 0%, #A7F3D0 100%)', text: '#059669', border: 'rgba(16, 185, 129, 0.15)' },
};

function cropImageByBbox(imageUrl: string, bbox?: number[]): Promise<string | null> {
  return new Promise((resolve) => {
    if (!imageUrl || !bbox || bbox.length < 4) { resolve(null); return; }
    const image = new Image();
    image.crossOrigin = 'anonymous';
    image.onload = () => {
      const [x1, y1, x2, y2] = bbox;
      const boxWidth = Math.max(x2 - x1, 1);
      const boxHeight = Math.max(y2 - y1, 1);
      const padding = Math.max(boxWidth, boxHeight) * 0.6;
      const cropX = Math.max(0, x1 - padding);
      const cropY = Math.max(0, y1 - padding);
      const cropRight = Math.min(image.naturalWidth, x2 + padding);
      const cropBottom = Math.min(image.naturalHeight, y2 + padding);
      const cropWidth = Math.max(cropRight - cropX, 1);
      const cropHeight = Math.max(cropBottom - cropY, 1);
      const canvas = document.createElement('canvas');
      canvas.width = 260; canvas.height = 260;
      const context = canvas.getContext('2d');
      if (!context) { resolve(null); return; }
      context.fillStyle = '#F8FAFF';
      context.fillRect(0, 0, canvas.width, canvas.height);
      const scale = Math.min(canvas.width / cropWidth, canvas.height / cropHeight);
      const drawWidth = cropWidth * scale;
      const drawHeight = cropHeight * scale;
      const drawX = (canvas.width - drawWidth) / 2;
      const drawY = (canvas.height - drawHeight) / 2;
      context.imageSmoothingEnabled = true;
      context.imageSmoothingQuality = 'high';
      context.drawImage(image, cropX, cropY, cropWidth, cropHeight, drawX, drawY, drawWidth, drawHeight);
      resolve(canvas.toDataURL('image/jpeg', 0.92));
    };
    image.onerror = () => resolve(null);
    image.src = imageUrl;
  });
}

function formatBbox(bbox?: number[]) {
  if (!bbox || bbox.length < 4) return 'Không có dữ liệu';
  return bbox.map((value) => Math.round(value * 100) / 100).join(', ');
}

function DetailRow({ label, value }: { label: string; value?: string | number | null }) {
  if (value === undefined || value === null || value === '') return null;
  return (
    <div
      className="grid gap-1 rounded-xl px-3.5 py-2.5"
      style={{
        background: 'linear-gradient(135deg, #F8FAFF 0%, #F1F5F9 100%)',
        border: '1px solid rgba(0, 0, 0, 0.03)',
      }}
    >
      <div style={{ fontSize: '11px', color: '#94A3B8', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em' }}>{label}</div>
      <div style={{ fontSize: '13.5px', color: '#1E293B', lineHeight: 1.55 }}>{value}</div>
    </div>
  );
}

export function SignResultCard({
  imageUrl, bbox, code, name, meaning, actionRequired, legalReference, speedLimit, confidence, category,
}: SignResultCardProps) {
  const [previewUrl, setPreviewUrl] = useState(imageUrl);
  const categoryStyle = categoryStyles[category];
  const confidenceColor = confidence >= 85 ? '#10B981' : confidence >= 60 ? '#F59E0B' : '#EF4444';

  useEffect(() => {
    let cancelled = false;
    setPreviewUrl(imageUrl);
    cropImageByBbox(imageUrl, bbox).then((croppedUrl) => {
      if (!cancelled && croppedUrl) setPreviewUrl(croppedUrl);
    });
    return () => { cancelled = true; };
  }, [imageUrl, bbox]);

  return (
    <div
      className="rounded-2xl p-5 transition-all duration-200"
      style={{
        background: '#FFFFFF',
        border: '1px solid rgba(0, 0, 0, 0.04)',
        boxShadow: '0 2px 12px rgba(0, 0, 0, 0.05), 0 0 1px rgba(0, 0, 0, 0.06)',
        width: 'min(320px, 100%)',
      }}
      onMouseEnter={(e) => { e.currentTarget.style.boxShadow = '0 8px 28px rgba(0, 0, 0, 0.08), 0 2px 6px rgba(0, 0, 0, 0.04)'; e.currentTarget.style.transform = 'translateY(-2px)'; }}
      onMouseLeave={(e) => { e.currentTarget.style.boxShadow = '0 2px 12px rgba(0, 0, 0, 0.05), 0 0 1px rgba(0, 0, 0, 0.06)'; e.currentTarget.style.transform = 'translateY(0)'; }}
    >
      {/* Sign image */}
      <div className="flex justify-center mb-4">
        <div
          className="rounded-2xl overflow-hidden"
          style={{
            width: '150px',
            height: '150px',
            background: 'linear-gradient(135deg, #F8FAFF 0%, #EEF2FF 100%)',
            border: '1px solid rgba(0, 0, 0, 0.04)',
            boxShadow: 'inset 0 2px 4px rgba(0, 0, 0, 0.02)',
          }}
        >
          <img src={previewUrl} alt={name} className="w-full h-full object-contain" />
        </div>
      </div>

      {/* Sign code */}
      <div
        className="text-center mb-1"
        style={{ fontFamily: 'JetBrains Mono, monospace', fontSize: '11px', color: '#94A3B8', fontWeight: 500 }}
      >
        {code}
      </div>

      {/* Sign name */}
      <h3
        className="text-center mb-3"
        style={{ fontSize: '14px', fontWeight: 700, color: '#0F172A', lineHeight: 1.4, letterSpacing: '-0.2px' }}
      >
        {name}
      </h3>

      {/* Confidence bar */}
      <div className="mb-3">
        <div className="flex items-center justify-between mb-1.5">
          <span style={{ fontSize: '11px', color: '#64748B', fontWeight: 500 }}>Độ chính xác</span>
          <span style={{ fontSize: '12px', fontWeight: 700, color: confidenceColor }}>{confidence}%</span>
        </div>
        <Progress
          value={confidence}
          className="h-1.5 w-full overflow-hidden rounded-full"
          style={{ background: 'rgba(0, 0, 0, 0.04)' }}
        >
          <div
            className="h-full rounded-full transition-all"
            style={{
              width: `${confidence}%`,
              background: `linear-gradient(90deg, ${confidenceColor} 0%, ${confidenceColor}CC 100%)`,
              boxShadow: `0 0 8px ${confidenceColor}40`,
            }}
          />
        </Progress>
      </div>

      {/* Category badge */}
      <div className="flex justify-center mb-4">
        <span
          className="px-3 py-1 rounded-full"
          style={{
            background: categoryStyle.bg,
            color: categoryStyle.text,
            fontSize: '11.5px',
            fontWeight: 600,
            border: `1px solid ${categoryStyle.border}`,
          }}
        >
          {category}
        </span>
      </div>

      {/* Action buttons */}
      <div className="flex gap-2">
        <Dialog>
          <DialogTrigger asChild>
            <button
              className="flex-1 py-2.5 rounded-xl transition-all duration-200"
              style={{
                background: 'linear-gradient(135deg, rgba(37, 99, 235, 0.06) 0%, rgba(37, 99, 235, 0.03) 100%)',
                border: '1px solid rgba(37, 99, 235, 0.1)',
                fontSize: '12.5px',
                color: '#1D4ED8',
                fontWeight: 600,
              }}
              onMouseEnter={(e) => { e.currentTarget.style.background = 'linear-gradient(135deg, rgba(37, 99, 235, 0.1) 0%, rgba(37, 99, 235, 0.06) 100%)'; }}
              onMouseLeave={(e) => { e.currentTarget.style.background = 'linear-gradient(135deg, rgba(37, 99, 235, 0.06) 0%, rgba(37, 99, 235, 0.03) 100%)'; }}
            >
              Xem chi tiết
            </button>
          </DialogTrigger>
          <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-3xl">
            <DialogHeader>
              <DialogTitle>{code} - {name}</DialogTitle>
            </DialogHeader>
            <div className="grid gap-4 md:grid-cols-[260px_1fr]">
              <div className="grid gap-3">
                <div
                  className="rounded-2xl overflow-hidden"
                  style={{
                    width: '100%', aspectRatio: '1 / 1',
                    background: 'linear-gradient(135deg, #F8FAFF 0%, #EEF2FF 100%)',
                    border: '1px solid rgba(0, 0, 0, 0.05)',
                  }}
                >
                  <img src={previewUrl} alt={`Vùng biển ${code}`} className="w-full h-full object-contain" />
                </div>
                {imageUrl && (
                  <div
                    className="rounded-2xl overflow-hidden"
                    style={{ background: '#F8FAFF', border: '1px solid rgba(0, 0, 0, 0.05)' }}
                  >
                    <img src={imageUrl} alt="Ảnh gốc" className="w-full max-h-48 object-contain" />
                  </div>
                )}
              </div>
              <div className="grid gap-3">
                <div className="grid grid-cols-2 gap-3">
                  <DetailRow label="Mã biển" value={code} />
                  <DetailRow label="Nhóm biển" value={category} />
                  <DetailRow label="Độ tin cậy" value={`${confidence}%`} />
                  <DetailRow label="Tọa độ bbox" value={formatBbox(bbox)} />
                  {speedLimit ? <DetailRow label="Tốc độ đọc được" value={`${speedLimit} km/h`} /> : null}
                </div>
                <DetailRow label="Ý nghĩa" value={meaning || 'Chưa có mô tả ý nghĩa trong cơ sở tri thức.'} />
                <DetailRow label="Hướng dẫn cần tuân theo" value={actionRequired || 'Cần quan sát và tuân thủ đúng nội dung biển báo.'} />
                <DetailRow label="Căn cứ pháp lý" value={legalReference || 'Chưa có căn cứ pháp lý trong cơ sở tri thức.'} />
              </div>
            </div>
          </DialogContent>
        </Dialog>
        <button
          className="flex-1 py-2.5 rounded-xl transition-all duration-200"
          style={{
            background: 'rgba(0, 0, 0, 0.02)',
            border: '1px solid rgba(0, 0, 0, 0.06)',
            fontSize: '12.5px',
            color: '#475569',
            fontWeight: 600,
          }}
          onMouseEnter={(e) => { e.currentTarget.style.background = 'rgba(0, 0, 0, 0.04)'; }}
          onMouseLeave={(e) => { e.currentTarget.style.background = 'rgba(0, 0, 0, 0.02)'; }}
        >
          Tra cứu văn bản
        </button>
      </div>
    </div>
  );
}
