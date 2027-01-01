import '../styles/globals.css';
import { AuthProvider } from '../context/AuthContext';
import { TenantProvider } from '../context/TenantContext';
import { AnimatePresence, motion } from 'framer-motion';
import Head from 'next/head';
import Script from 'next/script';
import { useRouter } from 'next/router';
import ProductionVersionBadge from '../components/ProductionVersionBadge';
import FrontendBuildGate from '../components/FrontendBuildGate';

const GOOGLE_TAG_MANAGER_ID = 'GTM-W4C6NB3C';

function GoogleTagManager() {
  return (
    <>
      <Script id="gtm-data-layer" strategy="afterInteractive">
        {`window.dataLayer = window.dataLayer || [];
window.dataLayer.push({ 'gtm.start': new Date().getTime(), event: 'gtm.js' });
function gtag(){window.dataLayer.push(arguments);}
gtag('js', new Date());`}
      </Script>
      <Script
        id="gtm-script"
        strategy="afterInteractive"
        src={`https://www.googletagmanager.com/gtm.js?id=${GOOGLE_TAG_MANAGER_ID}`}
      />
    </>
  );
}

function MyApp({ Component, pageProps }) {
  const router = useRouter();
  const publicSeoPaths = ['/features', '/dietitian-practice-management', '/nutritionist-practice-management', '/diet-plan-management', '/client-health-management', '/faq', '/privacy-policy', '/terms-of-service'];

  // The marketing root is deliberately isolated from authenticated bootstrap,
  // tenant resolution and the protected-workspace build gate.
  if (router.pathname === '/' || publicSeoPaths.includes(router.pathname)) {
    return (
      <>
        <GoogleTagManager />
        <Head>
          <link rel="icon" href="/zestiva-logo.png" type="image/png" />
          {router.pathname === '/' && <>
            <title>Zestiva 360 | Dietitian &amp; Consultant Practice Management Software</title>
            <meta name="description" content="Manage client health profiles, personalised diet plans, consultations, progress and follow-ups with Zestiva 360, an all-in-one practice management platform." />
            <link rel="canonical" href="https://consultant.nuetra.in/" />
            <meta property="og:title" content="Zestiva 360 | Dietitian &amp; Consultant Practice Management Software" />
            <meta property="og:description" content="Manage client health profiles, personalised diet plans, consultations, progress and follow-ups with Zestiva 360, an all-in-one practice management platform." />
            <meta property="og:url" content="https://consultant.nuetra.in/" />
            <meta property="og:type" content="website" />
            <meta name="twitter:card" content="summary_large_image" />
            <meta name="twitter:title" content="Zestiva 360 | Dietitian &amp; Consultant Practice Management Software" />
            <meta name="twitter:description" content="Manage client health profiles, personalised diet plans, consultations, progress and follow-ups with Zestiva 360, an all-in-one practice management platform." />
          </>}
        </Head>
        <Component {...pageProps} />
      </>
    );
  }

  return (
    <FrontendBuildGate>
      <GoogleTagManager />
      <AuthProvider>
        <TenantProvider>
      <Head>
        <link rel="icon" href="/zestiva-logo.png" type="image/png" />
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap"
          rel="stylesheet"
        />
      </Head>
      <AnimatePresence mode="wait" initial={false}>
        <motion.div
          key={router.asPath}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -6 }}
          transition={{ duration: 0.2, ease: 'easeOut' }}
        >
          <Component {...pageProps} />
        </motion.div>
      </AnimatePresence>
      <ProductionVersionBadge />
        </TenantProvider>
      </AuthProvider>
    </FrontendBuildGate>
  );
}

export default MyApp;   
