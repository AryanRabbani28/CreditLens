'use client';
import * as React from 'react';
import Link from 'next/link';
import { RotateCcw, Upload } from 'lucide-react';
import { Toolbar } from '@/components/creditlens/chrome';
import { Button, SyntheticBadge } from '@/components/creditlens/core';
import { Banner } from '@/components/creditlens/feedback';
import { useLang } from '@/components/creditlens/util';
import { Card } from '@/components/creditlens/screens/shared';
import { useDemo, useSetLang } from '@/components/app/Providers';
import { ModeSwitch } from '@/components/app/OfficerShell';
import { useReplayWeek, useResetDemo } from '@/lib/data/hooks';
import { ApiError } from '@/lib/data/source';

const SOURCE = process.env.NEXT_PUBLIC_DATA_SOURCE === 'http' ? 'http' : 'mock';

/** Hidden demo controls (FRONTEND.md §11.2): not linked from the navigation, reachable by URL. */
export default function DemoControls() {
  const lang = useLang();
  const setLang = useSetLang();
  const t = (en: string, bn: string) => (lang === 'bn' ? bn : en);
  const { setNewWeekUploaded } = useDemo();
  const replay = useReplayWeek();
  const reset = useResetDemo();
  const [confirming, setConfirming] = React.useState(false);

  const doReset = () => reset.mutate(undefined, {
    onSuccess: () => {
      setConfirming(false);
      setNewWeekUploaded(false);
      replay.reset();
      if (SOURCE === 'mock') window.location.reload(); // the mock keeps its state in memory
    },
  });
  const failure = (e: Error | null) => e && (
    <Banner tone={e instanceof ApiError && e.status === 409 ? 'info' : 'critical'}
      title={e instanceof ApiError && e.status === 404 ? t('Demo controls are off on this server', 'এই সার্ভারে ডেমো নিয়ন্ত্রণ বন্ধ') : e.message}>
      {e instanceof ApiError && e.status === 404 && t('Set DEMO_CONTROLS=1 on the API.', 'API-তে DEMO_CONTROLS=1 দিন।')}
    </Banner>
  );

  return (
    <>
      <Toolbar synthetic="mockup" lang={lang} onLangChange={setLang} title={<ModeSwitch />} />
      <main className="app-page">
        <div className="cl-pagehead">
          <div>
            <h1 className="large-title">{t('Demo controls', 'ডেমো নিয়ন্ত্রণ')}</h1>
            <p className="cl-pagehead__sub">
              {t('Data source', 'ডেটার উৎস')}: <strong>{SOURCE === 'http' ? t('live API', 'লাইভ API') : t('offline mock', 'অফলাইন মক')}</strong>
            </p>
          </div>
          <SyntheticBadge variant="synthetic" />
        </div>

        <Card title={t('Replay new week', 'নতুন সপ্তাহ চালান')}
          subtitle={t("Adds the demo borrower's prepared synthetic week, the same as Add new week on her Alerts tab.", 'ডেমো ঋণগ্রহীতার প্রস্তুত সিন্থেটিক সপ্তাহ যোগ করে, তার সতর্কতা ট্যাবের "নতুন সপ্তাহ যোগ করুন"-এর মতোই।')}
          actions={<Button icon={Upload} onClick={() => replay.mutate(undefined, { onSuccess: () => setNewWeekUploaded(true) })} disabled={replay.isPending}>{t('Replay', 'চালান')}</Button>}>
          {failure(replay.error)}
          {replay.data && (
            <p className="app-note">
              {t(`Added ${replay.data.document.rowCount} rows, ${replay.data.changes.length} changes.`, `${replay.data.document.rowCount}টি সারি, ${replay.data.changes.length}টি পরিবর্তন যোগ হয়েছে।`)}{' '}
              <Link href="/officer/borrowers/rina/alerts">{t("Open her alerts", 'তার সতর্কতা খুলুন')}</Link>
            </p>
          )}
        </Card>

        <Card title={t('Reset demo state', 'ডেমো রিসেট করুন')}
          subtitle={t('Deletes every decision, upload, correction and reconciliation action, then loads the synthetic seed again.', 'সব সিদ্ধান্ত, আপলোড, সংশোধন ও মিলানোর কাজ মুছে আবার সিন্থেটিক ডেটা লোড করে।')}
          actions={confirming
            ? <><Button variant="plain" onClick={() => setConfirming(false)}>{t('Cancel', 'বাতিল')}</Button><Button variant="destructive" icon={RotateCcw} onClick={doReset} disabled={reset.isPending}>{t('Reset now', 'এখনই রিসেট')}</Button></>
            : <Button variant="destructive" icon={RotateCcw} onClick={() => setConfirming(true)}>{t('Reset', 'রিসেট')}</Button>}>
          {failure(reset.error)}
          {reset.isSuccess && <p className="app-note">{t(`Seed loaded: ${reset.data.borrowers} borrowers.`, `সিড লোড হয়েছে: ${reset.data.borrowers} জন ঋণগ্রহীতা।`)}</p>}
        </Card>
      </main>
    </>
  );
}
