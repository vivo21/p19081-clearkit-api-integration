import {
  formatMoney,
  formatRate,
  STATUS_LABELS,
  type Declaration,
  type HsCode,
  type Status,
} from "../api";

interface Props {
  declaration: Declaration | null;
  hs?: HsCode;
  regionName?: string;
  busy: boolean;
  onDraftSubmit: (declarationNo: string) => void;
  onSync: (declarationNo: string) => void;
  onSupplement: (declarationNo: string) => void;
}

function StatusBadge({ status }: { status: Status }) {
  return <span className={`status status-${status}`}>{STATUS_LABELS[status]}</span>;
}

function formatUtc(value: string | null): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return (
    date.toLocaleString("zh-CN", {
      timeZone: "UTC",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    }) + " UTC"
  );
}

export default function DeclarationDetail({
  declaration,
  hs,
  regionName,
  busy,
  onDraftSubmit,
  onSync,
  onSupplement,
}: Props) {
  return (
    <aside className="card detail-card" aria-label="申报详情">
      <div className="card-heading">
        <div>
          <span className="eyebrow">单票详情</span>
          <h2>{declaration ? "申报详情" : "尚未选择申报单"}</h2>
        </div>
        {declaration && <StatusBadge status={declaration.status} />}
      </div>

      {!declaration ? (
        <div className="empty-detail">
          <div className="empty-illustration">CK</div>
          <p>从中间台账选择一张申报单，或在左侧提交新的清关申报。</p>
          <ul>
            <li>查看受理号与回执版本</li>
            <li>核对试算税费与平台税费差异</li>
            <li>查验中的申报可补资料重提</li>
          </ul>
        </div>
      ) : (
        <div className="detail-body">
          <div className="detail-hero">
            <span>申报单号</span>
            <strong>{declaration.declaration_no}</strong>
            <p>
              第 {declaration.piece_no} / {declaration.piece_count} 份
            </p>
          </div>
          <dl className="detail-grid">
            <div>
              <dt>申报号</dt>
              <dd>{declaration.submission_no}</dd>
            </div>
            <div>
              <dt>订单号</dt>
              <dd>{declaration.order_no}</dd>
            </div>
            <div>
              <dt>目的关区</dt>
              <dd>{regionName ?? declaration.region_code}</dd>
            </div>
            <div>
              <dt>商品编码</dt>
              <dd>{declaration.hs_code}</dd>
            </div>
            <div>
              <dt>商品名称</dt>
              <dd>{hs?.name ?? "—"}</dd>
            </div>
            <div>
              <dt>税率</dt>
              <dd>{hs ? formatRate(hs.tax_rate_bp) : "—"}</dd>
            </div>
            <div>
              <dt>申报金额</dt>
              <dd>{formatMoney(declaration.declared_value_cents)}</dd>
            </div>
            <div>
              <dt>版本</dt>
              <dd>第 {declaration.version} 版</dd>
            </div>
            <div>
              <dt>受理号</dt>
              <dd>{declaration.receipt_no ?? "待平台受理"}</dd>
            </div>
            <div>
              <dt>业务日期</dt>
              <dd>{declaration.business_date}</dd>
            </div>
            <div>
              <dt>试算税费</dt>
              <dd>{formatMoney(declaration.expected_tax_cents)}</dd>
            </div>
            <div>
              <dt>平台税费</dt>
              <dd>{formatMoney(declaration.platform_tax_cents)}</dd>
            </div>
            <div>
              <dt>税费差异</dt>
              <dd className={declaration.tax_difference_cents !== 0 ? "diff" : ""}>
                {formatMoney(declaration.tax_difference_cents)}
              </dd>
            </div>
            <div>
              <dt>补资料截止</dt>
              <dd>{formatUtc(declaration.supplement_due_at)}</dd>
            </div>
          </dl>

          {declaration.status === "draft" && (
            <button
              type="button"
              className="primary-button detail-action"
              disabled={busy}
              onClick={() => onDraftSubmit(declaration.declaration_no)}
            >
              {busy ? "正在提交…" : "提交这张草稿"}
            </button>
          )}
          {(declaration.status === "submitted" || declaration.status === "inspecting") && (
            <button
              type="button"
              className="primary-button detail-action"
              disabled={busy}
              onClick={() => onSync(declaration.declaration_no)}
            >
              {busy ? "正在同步…" : "同步回执"}
            </button>
          )}
          {declaration.status === "inspecting" && (
            <button
              type="button"
              className="ghost-button detail-supplement"
              disabled={busy}
              onClick={() => onSupplement(declaration.declaration_no)}
            >
              补资料并重提
            </button>
          )}
          <div className="detail-note">
            状态与版本只由验签回执或平台轮询推进；页面不会直接改写状态机。
          </div>
        </div>
      )}
    </aside>
  );
}
