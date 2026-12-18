'use client';
import { ScrollText } from 'lucide-react';
import { formatBDT, formatDate, Masked, T, useLang } from '@/components/creditlens/util';
import { Button } from '@/components/creditlens/core';
import { StatTile, TracedFigure } from '@/components/creditlens/data';
import { Banner, EmptyState } from '@/components/creditlens/feedback';
import { ParticleBars } from '@/components/creditlens/charts';
import { Card } from '@/components/creditlens/screens/shared';
import { useBorrowers, useDecisions } from '@/lib/data/hooks';
import type { Decision, DecisionTerms } from '@/lib/data/types';
import { REASONS } from '@/lib/mock';

export default function Overrides() {
  const lang = useLang();
  const t = (en: string, bn: string) => (lang === 'bn' ? bn : en);
  const q = useDecisions();
  const people = useBorrowers();
  const nameOf = (id: string) => people.data?.find((b) => b.id === id)?.name;
  const OUTCOME = { approve: t('Approve', 'অনুমোদন'), modify: t('Modify', 'পরিবর্তন'), decline: t('Decline', 'প্রত্যাখ্যান') };
  const terms = (x: DecisionTerms) =>
    `${formatBDT(x.amount, { lang })} · ${formatBDT(x.instalment, { lang })} ${t('weekly', 'সাপ্তাহিক')} · ${x.schedule === 'fitted' ? t('fitted', 'মানানসই') : t('rigid', 'সমান কিস্তি')}`;
  const reasonLabel = (code?: string) => {
    const r = REASONS.find((x) => x.code === code);
    return r ? (lang === 'bn' ? r.bn : r.en) : undefined;
  };

  const head = (
    <div className="cl-pagehead">
      <div>
        <h1 className="large-title"><T>Override log</T></h1>
        <p className="cl-pagehead__sub">{t('Every decision, and where it differs from the recommendation, with the reason the officer gave', 'প্রতিটি সিদ্ধান্ত, এবং যেখানে তা সুপারিশ থেকে আলাদা, কর্মকর্তার দেওয়া কারণসহ')}</p>
      </div>
    </div>
  );
  if (q.isPending) {
    return <>{head}<div className="cl-skeleton-rows" role="status" aria-busy="true"><span className="cl-sr-only">{t('Loading decisions…', 'সিদ্ধান্ত লোড হচ্ছে…')}</span><span className="cl-skeleton" /><span className="cl-skeleton" /><span className="cl-skeleton" /></div></>;
  }
  if (q.error) {
    return <>{head}<Banner tone="critical" title={t("Couldn't load the decisions", 'সিদ্ধান্ত লোড করা যায়নি')} action={<Button onClick={() => q.refetch()}>{t('Try again', 'আবার চেষ্টা করুন')}</Button>}>{t('Try again in a moment.', 'একটু পরে আবার চেষ্টা করুন।')}</Banner></>;
  }

  const rows: Decision[] = q.data;
  const overrides = rows.filter((d) => d.isOverride);
  const counts = REASONS.map((r) => ({ ...r, n: overrides.filter((d) => d.reasonCode === r.code).length }));
  const top = counts.reduce((a, b) => (b.n > a.n ? b : a));
  return (
    <>
      {head}
      <div className="cl-grid cl-grid--4">
        <StatTile label={t('Decisions', 'সিদ্ধান্ত')} figure={<TracedFigure value={rows.length} unit="count" provenance="observed" label="Decisions" size="xl" />} caption={t('Recorded by officers', 'কর্মকর্তাদের সংরক্ষিত')} />
        <StatTile label={t('Overrides', 'ওভাররাইড')} figure={<TracedFigure value={overrides.length} unit="count" provenance="observed" label="Overrides" size="xl" />}
          caption={t(`of ${rows.length} decisions differ from the recommendation`, `${rows.length}টি সিদ্ধান্তের মধ্যে সুপারিশ থেকে আলাদা`)} />
        <StatTile label={t('Top reason', 'প্রধান কারণ')} figure={<span className="title-2">{top.n ? reasonLabel(top.code) : '—'}</span>}
          caption={top.n ? `${top.n} ${t(top.n === 1 ? 'decision' : 'decisions', 'সিদ্ধান্ত')}` : undefined} />
      </div>

      <Card title={t('By reason code', 'কারণ অনুযায়ী')}>
        <ParticleBars bars={counts.map((c) => ({ key: c.code, label: lang === 'bn' ? c.bn : c.en, value: c.n }))} unit={['decision', 'decisions']} caption="Overrides by reason code" />
      </Card>

      <Card pad={false} title={t('Decisions', 'সিদ্ধান্ত')}>
        {rows.length === 0 ? (
          <EmptyState icon={ScrollText} title={t('No decisions yet', 'এখনও কোনো সিদ্ধান্ত নেই')}>
            {t('Every decision is recorded here. Modify and Decline carry the reason, so the branch can see where the recommendation and the officer differ.',
              'প্রতিটি সিদ্ধান্ত এখানে থাকে। পরিবর্তন ও প্রত্যাখ্যানের সঙ্গে কারণ থাকে, যাতে শাখা দেখতে পারে কোথায় সুপারিশ ও কর্মকর্তার মত আলাদা।')}
          </EmptyState>
        ) : (
          <div className="cl-table-wrap">
            <table className="cl-table">
              <thead><tr>
                <th scope="col">{t('Date', 'তারিখ')}</th><th scope="col">{t('Borrower', 'ঋণগ্রহীতা')}</th><th scope="col">{t('Recommendation', 'সুপারিশ')}</th>
                <th scope="col">{t('Decision', 'সিদ্ধান্ত')}</th><th scope="col">{t('Reason code', 'কারণের ধরন')}</th><th scope="col" className="app-th-wide">{t('Reason', 'কারণ')}</th><th scope="col">{t('Officer', 'কর্মকর্তা')}</th>
              </tr></thead>
              <tbody>
                {rows.map((d) => {
                  const name = nameOf(d.borrowerId);
                  return (
                    <tr key={d.id}>
                      <td className="cl-nowrap cl-muted">{formatDate(d.at, { lang, short: true })}</td>
                      <td>{name ? <Masked value={name} /> : <span className="cl-muted">{t('Unknown borrower', 'অজানা ঋণগ্রহীতা')}</span>}</td>
                      <td>{d.recommendation ? terms(d.recommendation) : <span className="cl-muted">{t('None: insufficient evidence', 'নেই: প্রমাণ অপর্যাপ্ত')}</span>}</td>
                      <td><span className="cl-strong">{OUTCOME[d.outcome]}</span>{d.final && <div className="cl-muted">{terms(d.final)}</div>}</td>
                      <td>{reasonLabel(d.reasonCode) ?? <span className="cl-muted">—</span>}</td>
                      <td>{d.reasonText ? <Masked kind="text" value={d.reasonText} names={name ? [name] : []} /> : <span className="cl-muted">—</span>}</td>
                      <td className="cl-nowrap"><Masked value={d.officer} /></td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  );
}
