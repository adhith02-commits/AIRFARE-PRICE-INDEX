import React, { useState } from 'react';
import { Award, CheckCircle2, FileText, Mail, Send, Users } from 'lucide-react';
import { apiFetch, getExportUrl } from '@/services/api';
import { useToast } from '@/contexts/ToastContext';

export const ResearchPage: React.FC = () => (
  <div className="space-y-6">
    <div>
      <h1 className="text-2xl font-extrabold tracking-tight text-[#101B35] dark:text-white">
        CPI Augmentation &amp; Aviation Price Research
      </h1>
      <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
        Technical brief on integrating high-frequency online airfare quotes into national price statistics.
      </p>
    </div>

    <div className="grid gap-6 lg:grid-cols-3">
      <div className="apix-card p-6 lg:col-span-2 space-y-4 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
        <h2 className="text-lg font-bold text-[#101B35] dark:text-white">
          Why Conventional Monthly Price Surveys Miss Dynamic Airfares
        </h2>
        <p>
          Domestic airlines adjust ticket inventory continuously across fare buckets based on load factors, days to
          departure, and day-of-week demand. Sampling a single point quote once per month introduces high variance and
          obscures real consumer expenditure trends.
        </p>
        <p>
          APIx addresses this through structured multi-horizon sampling (1–3, 4–7, 8–14, 15–30, and 31–60 days before
          departure), strict separation of mandatory taxes/UDF from base tariffs, and outlier auditing via IQR + Z-score
          guardrails.
        </p>
        <div className="grid gap-3 pt-2 sm:grid-cols-2">
          <div className="rounded-xl bg-slate-50 p-4 dark:bg-slate-900/70">
            <h3 className="font-bold text-[#101B35] dark:text-white">Tax Policy Isolation</h3>
            <p className="mt-1 text-xs">
              Tracking both tax-inclusive and tax-exclusive indices allows economists to distinguish airport fee
              revisions from airline yield expansion.
            </p>
          </div>
          <div className="rounded-xl bg-slate-50 p-4 dark:bg-slate-900/70">
            <h3 className="font-bold text-[#101B35] dark:text-white">Jevons Geometric Check</h3>
            <p className="mt-1 text-xs">
              Parallel geometric mean aggregation controls substitution bias and dampens extreme festival surge spikes.
            </p>
          </div>
        </div>
      </div>

      <div className="apix-card flex flex-col justify-between p-6">
        <div>
          <span className="text-xs font-bold uppercase tracking-wider text-blue-600">Publications &amp; Exports</span>
          <h3 className="mt-2 text-lg font-bold text-[#101B35] dark:text-white">Statistical Briefings</h3>
          <p className="mt-2 text-xs leading-relaxed text-slate-500">
            Download the live generated statistical bulletin containing route indices, airline spreads, and methodology notes.
          </p>
        </div>
        <div className="mt-6 space-y-2.5">
          <a href={getExportUrl('pdf')} className="apix-btn-primary w-full text-xs">
            <FileText className="h-4 w-4" /> Download Branded PDF Bulletin
          </a>
          <a href={getExportUrl('xlsx')} className="apix-btn-secondary w-full text-xs">
            Download Multi-Sheet Excel Workbook
          </a>
          <a href={getExportUrl('csv')} className="apix-btn-secondary w-full text-xs">
            Download Raw CSV Summary
          </a>
        </div>
      </div>
    </div>
  </div>
);

export const AboutPage: React.FC = () => (
  <div className="space-y-6">
    <div>
      <h1 className="text-2xl font-extrabold tracking-tight text-[#101B35] dark:text-white">
        About APIx &amp; Team Binary Beasts
      </h1>
      <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
        Smart India Hackathon 2026 · Problem Statement SIH26056 · Ministry of Statistics and Programme Implementation (MoSPI)
      </p>
    </div>

    <div className="grid gap-6 md:grid-cols-2">
      <div className="apix-card p-6">
        <div className="flex items-center gap-2 text-blue-600">
          <Award className="h-5 w-5" />
          <h2 className="text-base font-bold text-[#101B35] dark:text-white">Project Mandate (SIH26056)</h2>
        </div>
        <p className="mt-3 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
          APIx is engineered as a national-grade economic intelligence prototype capable of automated fare collection,
          statistical cleaning, transparent index calculation, and policy-ready dissemination for domestic aviation in India.
        </p>
        <ul className="mt-4 space-y-2 text-xs text-slate-600 dark:text-slate-300">
          <li className="flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4 text-emerald-600" />
            <span>Normalized 20+ table relational schema with Alembic migrations</span>
          </li>
          <li className="flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4 text-emerald-600" />
            <span>Modular compliant adapters respecting robots.txt and rate caps</span>
          </li>
          <li className="flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4 text-emerald-600" />
            <span>Reproducible synthetic demonstration mode clearly distinguished from live feeds</span>
          </li>
        </ul>
      </div>

      <div className="apix-card p-6">
        <div className="flex items-center gap-2 text-cyan-600">
          <Users className="h-5 w-5" />
          <h2 className="text-base font-bold text-[#101B35] dark:text-white">Team Binary Beasts</h2>
        </div>
        <p className="mt-3 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
          Built by a multidisciplinary engineering and data science team focused on Smart Automation, econometric index
          rigor, cybersecurity, and accessible government-fintech UX.
        </p>
        <div className="mt-4 rounded-xl bg-slate-50 p-4 text-xs dark:bg-slate-900/70">
          <p className="font-semibold text-[#101B35] dark:text-white">Tagline</p>
          <p className="mt-0.5 text-slate-500">&ldquo;What Indian Travellers Actually Pay.&rdquo;</p>
          <p className="mt-3 font-semibold text-[#101B35] dark:text-white">Domain</p>
          <p className="mt-0.5 text-slate-500">Smart Automation · Economic Price Statistics</p>
        </div>
      </div>
    </div>
  </div>
);

export const ContactPage: React.FC = () => {
  const { pushToast } = useToast();
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [organization, setOrganization] = useState('');
  const [subject, setSubject] = useState('');
  const [message, setMessage] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await apiFetch('/contact', {
        method: 'POST',
        body: JSON.stringify({ name, email, organization, subject, message }),
      });
      setSubmitted(true);
      pushToast('Inquiry submitted', 'success', 'Recorded for the APIx / Binary Beasts research team.');
      setName('');
      setEmail('');
      setOrganization('');
      setSubject('');
      setMessage('');
    } catch (err: any) {
      pushToast('Submission failed', 'error', err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold tracking-tight text-[#101B35] dark:text-white">
          Contact &amp; Institutional Inquiries
        </h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Reach out regarding MoSPI CPI research collaboration, permitted airline API partnerships, or SIH26056 evaluation.
        </p>
      </div>

      <div className="apix-card p-6 sm:p-8">
        {submitted && (
          <div className="mb-5 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-xs text-emerald-800 dark:border-emerald-900/50 dark:bg-emerald-950/30 dark:text-emerald-200">
            Your message has been securely persisted to the APIx inquiries log. Thank you!
          </div>
        )}
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold">Full Name</label>
              <input
                required
                minLength={2}
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="apix-input"
                placeholder="Dr. Ananya Verma"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Email Address</label>
              <input
                required
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="apix-input"
                placeholder="name@institution.gov.in"
              />
            </div>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold">Organization (Optional)</label>
              <input
                value={organization}
                onChange={(e) => setOrganization(e.target.value)}
                className="apix-input"
                placeholder="MoSPI / DGCA / University"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Subject</label>
              <input
                required
                minLength={3}
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                className="apix-input"
                placeholder="Methodology / Partner API Access"
              />
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Message</label>
            <textarea
              required
              minLength={10}
              rows={4}
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              className="apix-input"
              placeholder="Provide details on your query..."
            />
          </div>
          <button type="submit" disabled={submitting} className="apix-btn-primary">
            <Send className="h-4 w-4" />
            <span>{submitting ? 'Submitting...' : 'Send Inquiry'}</span>
          </button>
        </form>
      </div>
    </div>
  );
};

