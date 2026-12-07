// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import starlightLlmsTxt from 'starlight-llms-txt';

// https://astro.build/config
export default defineConfig({
	// Served from the root of the Cloudflare Pages domain, so no `base`.
	site: 'https://eero-exporter-docs.pages.dev',
	integrations: [
		starlight({
			title: 'eero-exporter',
			description:
				'Prometheus exporter for Eero mesh Wi-Fi networks: install it, sign in, scrape 206 metrics, import the Grafana dashboard, and look up every metric, label, and option.',
			social: [
				{
					icon: 'github',
					label: 'GitHub',
					href: 'https://github.com/fulviofreitas/eero-prometheus-exporter',
				},
			],
			editLink: {
				baseUrl: 'https://github.com/fulviofreitas/eero-prometheus-exporter/edit/master/docs/',
			},
			// Pagefind full-text search is built into Starlight; stated explicitly.
			pagefind: true,
			lastUpdated: false,
			logo: { src: './src/assets/logo.svg', alt: '', replacesTitle: false },
			favicon: '/favicon.svg',
			titleDelimiter: '·',
			head: [{ tag: 'meta', attrs: { name: 'theme-color', content: '#0a0d12' } }],
			customCss: ['./src/styles/theme.css', './src/styles/site.css', './src/styles/reference.css'],
			components: {
				Hero: './src/components/Hero.astro',
				MarkdownContent: './src/components/MarkdownContent.astro',
			},
			expressiveCode: {
				themes: ['github-dark-default', 'github-light-default'],
				styleOverrides: {
					borderRadius: '0.65rem',
					borderColor: 'var(--ea-border-strong)',
					codeFontFamily: "'JetBrains Mono Variable', ui-monospace, SFMono-Regular, Menlo, monospace",
					codeFontSize: '0.8125rem',
					codeLineHeight: '1.7',
					uiFontFamily: "'Inter Variable', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
					codePaddingBlock: '0.9rem',
					codePaddingInline: '1.1rem',
					frames: {
						shadowColor: 'transparent',
						editorActiveTabIndicatorTopColor: 'transparent',
						editorActiveTabIndicatorBottomColor: 'var(--sl-color-accent)',
					},
				},
			},
			plugins: [
				// Machine-readable docs for AI agents: /llms.txt, /llms-full.txt, /llms-small.txt
				// and one file per custom set under /_llms-txt/.
				starlightLlmsTxt({
					projectName: 'eero-prometheus-exporter',
					description:
						'eero-prometheus-exporter is an unofficial, read-only-by-default Prometheus exporter for Eero mesh Wi-Fi networks, built on the eero-api Python SDK. The `eero-exporter` CLI signs in with a one-time code, collects in a background loop, and serves cached metrics on port 10052 at /metrics.',
					details:
						'- Install with `pip install eero-prometheus-exporter` or run the `ghcr.io/fulviofreitas/eero-prometheus-exporter` image; sign in once with `eero-exporter login`, then run `eero-exporter serve`.\n- Every option is a CLI flag, an `EERO_EXPORTER_*` environment variable, and (for `serve`) a YAML key. Precedence: CLI flag, environment variable, YAML file, built-in default.\n- Only use metric and label names from the metrics reference. The `status` label of `eero_exporter_api_requests_total` is a closed set; `premium_required`, `feature_unavailable`, and `not_found` are expected states, not failures.\n- `/metrics` is unauthenticated and lists devices by name and MAC address. Keep it on a trusted network.',
					customSets: [
						{
							label: 'Guides',
							description:
								'Installation, sign-in, configuration, Docker, Prometheus, Grafana, alerting, cardinality, and upgrade guides.',
							paths: ['getting-started/**', 'configure/**', 'guides/**'],
						},
						{
							label: 'Reference',
							description:
								'Every metric with type, labels, source path, and evidence level; the CLI; and the HTTP endpoints.',
							paths: ['reference/**'],
						},
					],
					promote: ['index*', 'getting-started/**'],
					demote: ['project/**'],
				}),
			],
			sidebar: [
				{
					label: 'Start here',
					items: [
						{ label: 'Introduction', slug: 'getting-started/introduction' },
						{ label: 'Installation', slug: 'getting-started/installation' },
						{ label: 'Quick start', slug: 'getting-started/quick-start' },
					],
				},
				{
					label: 'Configure',
					items: [
						{ label: 'Authentication and sessions', slug: 'configure/authentication' },
						{ label: 'Configuration', slug: 'configure/configuration' },
						{ label: 'Docker', slug: 'configure/docker' },
						{ label: 'Security', slug: 'configure/security' },
					],
				},
				{
					label: 'Guides',
					items: [
						{ label: 'Scrape with Prometheus', slug: 'guides/prometheus' },
						{ label: 'Import the Grafana dashboard', slug: 'guides/grafana' },
						{ label: 'Alerting and recording rules', slug: 'guides/alerting' },
						{ label: 'Reduce cardinality', slug: 'guides/cardinality' },
						{ label: 'Upgrade from 3.x', slug: 'guides/upgrade-from-3x' },
						{ label: 'Recipes', slug: 'guides/recipes' },
					],
				},
				{
					label: 'Reference',
					items: [
						{ label: 'Metrics', slug: 'reference/metrics' },
						{ label: 'CLI', slug: 'reference/cli' },
						{ label: 'HTTP endpoints', slug: 'reference/endpoints' },
					],
				},
				{
					label: 'Help',
					collapsed: true,
					items: [
						{ label: 'FAQ', slug: 'help/faq' },
						{ label: 'Troubleshooting', slug: 'help/troubleshooting' },
					],
				},
				{
					label: 'Project',
					collapsed: true,
					items: [
						{ label: 'Release and migration notes', slug: 'project/migration' },
						{ label: 'Development', slug: 'project/development' },
						{ label: 'Contributing', slug: 'project/contributing' },
						{ label: 'Use with AI agents', slug: 'project/ai-agents' },
						{
							label: 'Changelog',
							link: 'https://github.com/fulviofreitas/eero-prometheus-exporter/blob/master/CHANGELOG.md',
							attrs: { target: '_blank', rel: 'noopener' },
						},
					],
				},
			],
		}),
	],
});
