"""Run with .venv/bin/python -m unittest -v (no running server required)."""
from pathlib import Path
from urllib.parse import urlsplit
import json
import base64
import hashlib
import re
import unittest
from bs4 import BeautifulSoup

ROOT = Path(__file__).parent / "public"


class BaselineTests(unittest.TestCase):
    def test_all_six_pages_available(self):
        self.assertEqual(len(list(ROOT.rglob("*.html"))), 6)

    def test_local_links_and_assets_exist(self):
        for page in ROOT.rglob("*.html"):
            soup = BeautifulSoup(page.read_text(), "html.parser")
            for tag in soup.find_all(True):
                urls = [tag.get("src", ""), tag.get("href", ""), tag.get("poster", "")]
                urls += [item.strip().split()[0] for item in tag.get("srcset", "").split(",") if item.strip()]
                if tag.name == "script" and tag.get("type") == "application/json":
                    urls += [item["url"] for item in json.loads(tag.string or "{}").get("items", []) if "url" in item]
                for url in urls:
                    if url.startswith("/") and not url.startswith("//"):
                        local = ROOT / urlsplit(url).path.lstrip("/")
                        self.assertTrue(local.is_file() or (local / "index.html").is_file(), f"{page}: {url}")

    def test_no_production_analytics_or_contact_forms(self):
        for page in ROOT.rglob("*.html"):
            text = page.read_text()
            self.assertNotIn("googletagmanager.com", text)
            soup = BeautifulSoup(text, "html.parser")
            self.assertFalse(soup.select("form, input, textarea"))

    def test_no_unresolved_capture_errors(self):
        manifest = json.loads((ROOT.parent / "capture-manifest.json").read_text())
        self.assertFalse([item for item in manifest["failures"] if "error" in item])

    def test_sticker_is_hidden_with_css_only(self):
        for page in ROOT.rglob("*.html"):
            soup = BeautifulSoup(page.read_text(), "html.parser")
            style = soup.select_one("#portfolio-branding")
            self.assertIsNotNone(style, str(page))
            self.assertIn(".w-webflow-badge", style.get_text())
            self.assertIn("display: none !important", style.get_text())

    def test_homepage_contact_section_and_side_ctas_removed(self):
        soup = BeautifulSoup((ROOT / "index.html").read_text(), "html.parser")
        self.assertFalse(soup.select(".social-block, .social-link"))
        self.assertIsNone(soup.select_one("#contact"))
        self.assertNotIn("Got a project in mind?", soup.get_text())
        self.assertNotIn("Drop me a line!", soup.get_text())
        self.assertNotIn("Let's make something awesome together.", soup.get_text())
        self.assertIsNotNone(soup.select_one("footer"))

    def test_no_contact_navigation_or_dead_contact_links(self):
        for page in ROOT.rglob("*.html"):
            soup = BeautifulSoup(page.read_text(), "html.parser")
            self.assertEqual(
                [a.get_text(" ", strip=True) for a in soup.select(".nav-menu a")],
                ["Home", "About Me", "Projects"],
            )
            self.assertFalse(soup.select('a[href="/#contact"], a[href="#contact"], a[href="/contact"]'))

    def test_sticky_navigation_stylesheet_on_all_pages(self):
        css = ROOT / "assets/portfolio.css"
        version = hashlib.sha256(css.read_bytes()).hexdigest()[:12]
        self.assertIn("position: sticky", css.read_text())
        for page in ROOT.rglob("*.html"):
            soup = BeautifulSoup(page.read_text(), "html.parser")
            self.assertIsNotNone(soup.select_one(".navbar.w-nav"))
            self.assertIsNotNone(soup.select_one(f'link[href="/assets/portfolio.css?v={version}"]'))

    def test_about_me_contact_links(self):
        soup = BeautifulSoup((ROOT / "aboutme/index.html").read_text(), "html.parser")
        links = soup.select_one(".column-paragraph .about-contact-links")
        self.assertIsNotNone(links)
        email = links.select_one('a[href="mailto:scyl182011@gmail.com"]')
        self.assertEqual(email.get_text(), "Email")
        self.assertNotIn("scyl182011@gmail.com", links.get_text())
        linkedin = links.select_one('a[href="https://www.linkedin.com/in/sheenachan11"]')
        self.assertIsNotNone(linkedin)
        self.assertEqual(linkedin["target"], "_blank")
        self.assertIn("noopener", linkedin["rel"])

    def test_petpal_archived_not_public(self):
        self.assertFalse((ROOT / "project/petpal").exists())
        archived = BeautifulSoup((ROOT.parent / "archive/petpal/index.html").read_text(), "html.parser")
        self.assertIn("Petpal", archived.get_text())
        for page in ROOT.rglob("*.html"):
            self.assertNotIn("/project/petpal", page.read_text())

    def test_step_by_step_minimum_type_size(self):
        css = (ROOT / "assets/step-by-step-case-study.css").read_text()
        for size in re.findall(r"(?:font-size:|font:\s*\d+)\s*(\d+)px", css):
            self.assertGreaterEqual(int(size), 15)

    def test_dot_patterns_share_size_and_motion(self):
        css = (ROOT / "assets/portfolio.css").read_text()
        rule = css.split(".dotted-pattern {", 1)[1].split("}", 1)[0]
        self.assertIn("background-size: 20px 20px !important", rule)
        self.assertIn("var(--dot-shift, 0px)", rule)
        script = ROOT / "assets/dots.js"
        version = hashlib.sha256(script.read_bytes()).hexdigest()[:12]
        for page in ROOT.rglob("*.html"):
            soup = BeautifulSoup(page.read_text(), "html.parser")
            self.assertIsNotNone(soup.select_one(f'script[src="/assets/dots.js?v={version}"]'), page)
        for name in ("step-by-step-case-study.css", "sarinc.css", "womens-wilderness.css"):
            self.assertNotIn("714e046ac814392e5cf2.svg", (ROOT / "assets" / name).read_text())

    def test_case_study_bottom_nav(self):
        expected = {
            "step-by-step": ("/project/sarinc", "/project/womens-wilderness"),
            "womens-wilderness": ("/project/step-by-step", "/project/sarinc"),
            "sarinc": ("/project/womens-wilderness", "/project/step-by-step"),
        }
        for slug, (prev, nxt) in expected.items():
            soup = BeautifulSoup((ROOT / f"project/{slug}/index.html").read_text(), "html.parser")
            nav = soup.select_one(".button-container.project-page")
            self.assertIsNone(nav.select_one(".grid-button-wrapper"))
            links = {a.get_text(strip=True): a["href"] for a in nav.select("a.outlined-btn:not(.w-condition-invisible)")}
            self.assertEqual(links, {"Prev Project": prev, "Next Project": nxt})

    def test_new_project_available_in_all_lists(self):
        for name in ("index.html", "latestprojects/index.html", "aboutme/index.html"):
            soup = BeautifulSoup((ROOT / name).read_text(), "html.parser")
            cards = soup.select(".step-card")
            self.assertEqual(len(cards), 1)
            self.assertEqual(cards[0].name, "a")
            self.assertEqual(cards[0].get("href"), "/project/step-by-step/")
            self.assertFalse(cards[0].has_attr("tabindex"))
            self.assertFalse(cards[0].has_attr("role"))
            self.assertIsNone(cards[0].find("a"))
            self.assertTrue(cards[0].select_one("img")["alt"])
            self.assertNotIn("height", cards[0].select_one("img").attrs)
            self.assertIn("Step by Step", cards[0].get_text())
        soup = BeautifulSoup((ROOT / "project/step-by-step/index.html").read_text(), "html.parser")
        for phrase in ("U.S. College Students", "Movement Breaks", "We iterated on our design after 5 rounds of usability testing"):
            self.assertIn(phrase, soup.get_text())
        self.assertEqual(
            soup.h1.get_text(),
            "Helping U.S. College Students Build Movement Breaks into Daily Life",
        )
        self.assertEqual(soup.select_one(".project-page a.outlined-btn")["href"], "/project/sarinc")

    def test_requested_project_order(self):
        expected = ["/project/step-by-step/", "/project/womens-wilderness", "/project/sarinc"]
        for name in ("index.html", "latestprojects/index.html", "aboutme/index.html"):
            soup = BeautifulSoup((ROOT / name).read_text(), "html.parser")
            cards = soup.select(".project-wrapper > :is(a.project-img, .step-card)")
            self.assertEqual([c.get("href", "Step by Step") for c in cards], expected)

    def test_small_angel_rescue_case_study_graphics_and_original_homepage(self):
        page = ROOT / "project/sarinc/index.html"
        soup = BeautifulSoup(page.read_text(), "html.parser")
        text = soup.get_text(" ", strip=True)
        for phrase in (
            "Maryland area",
            "Quantitative and qualitative research",
            "In my previous job, I used Google Analytics(GA) to pull site reports. I thought I could do the same for Small Angel Rescue to monitor user behavior, so I set it up on their site and started collecting and analyzing user data.",
            "I’ve also interviewed the volunteers",
            "After receiving all the responses, I gathered and analyzed the data through affinity mapping",
            "It is a great technique for stakeholders to digest complex data in an easy-to-understand overview.",
            "Original Small Angels Rescue homepage.",
            "The responses gave me background details of our users, and I created Marissa to represent the user group.",
            "I've also uncovered the user pain point:",
            "As I was new to the animal rescue platform, I conducted a competitive analysis",
            "After I had some basic understanding of the animal rescue platforms, I brainstormed different potential solutions to address the user pain points",
            "How might we make it easier for first-time pet owners",
            "Since the data on GA showed that over 68% of our users use mobile to browse the site",
            "pet-care page views had doubled",
            "engagement time was 5% longer",
            "transparent navbar in the desktop mode",
            "I missed collaborating with a broader team",
            "think more holistically about the experience",
        ):
            self.assertIn(phrase, text)
        self.assertNotIn("How we worked together", text)
        background = soup.select_one("section.process .ww-copy")
        paragraphs = background.find_all("p", recursive=False)
        self.assertEqual(len(paragraphs), 2)
        self.assertEqual(paragraphs[1].get_text(strip=True), "In this project, I worked with them to redesign the homepage so they could use it to educate pet owners about proper animal care.")
        infographic = soup.select_one('img[src="/assets/82f4e85c35d74c5103d7.png"]')
        summary_figure = infographic.find_parent("figure")
        self.assertEqual(
            summary_figure.figcaption.get_text(strip=True),
            "It is a great technique for stakeholders to digest complex data in an easy-to-understand overview.",
        )
        self.assertEqual(soup.select_one("h1#case-title").get_text(strip=True), "Driving Traffic to Pet Care Resources Through Homepage Redesign")
        self.assert_shared_case_header(soup, "sarinc")
        self.assertEqual(len(soup.select("section.process .ww-copy")), 2)
        self.assertIsNotNone(soup.select_one("section.takeaway .ww-copy"))
        ww_version = hashlib.sha256((ROOT / "assets/womens-wilderness.css").read_bytes()).hexdigest()[:12]
        self.assertIsNotNone(soup.select_one(f'link[href="/assets/womens-wilderness.css?v={ww_version}"]'))
        for label in ("My Role", "My deliverables", "Duration"):
            self.assertIsNotNone(soup.find("dt", string=lambda value: value and value.strip().lower() == label.lower()))
        analysis = soup.find("h3", string="Exploring solutions")
        first = analysis.find_next_sibling("p")
        table = first.find_next_sibling("figure").select_one("img")
        self.assertEqual(table["src"], "/assets/4bb2262b74a8b8255b70.png")
        self.assertIn("competitive analysis table", table["alt"].lower())
        self.assertIn("sarinc-competitive-analysis", table.find_parent("figure")["class"])
        self.assertEqual(table.find_parent("a")["href"], "/assets/4fd5c673d0a40210130b.png")
        self.assertIn("After I had some basic understanding", table.find_parent("figure").find_next_sibling("p").get_text())
        hmw = soup.select_one("p.sarinc-hmw")
        self.assertIn("How might we make it easier for first-time pet owners", hmw.get_text())
        usability = soup.find("h4", string="Usability testing")
        introduction = usability.find_next_sibling()
        self.assertEqual(introduction.name, "p")
        self.assertEqual(
            introduction.get_text(),
            "Since the data on GA showed that over 68% of our users use mobile to browse the site, I decided to use a mobile-first approach to create three different designs. I shared them with volunteers in usability tests and asked them to choose the version they prefer:",
        )
        self.assertEqual(introduction.find_next_sibling().name, "ul")
        tasks = introduction.find_next_sibling("ul").find_all("li", recursive=False)
        for task, label, image in (
            (tasks[0], "Find the pet-care pages and learn how to care for the animals.", "/assets/981e1bab94bec0e10401.png"),
            (tasks[1], "Find the adoption information.", "/assets/1d0197b0d181b26f3f5c.png"),
        ):
            self.assertTrue(task.get_text(strip=True).startswith(label))
            self.assertEqual(task.select_one("figure a")["href"], image)
        showcase = soup.select_one(".sarinc-device-showcase")
        self.assertEqual(showcase.find_previous_sibling("p").get_text().strip().split(".")[0], "The site was managed by stakeholders who were unfamiliar with WordPress")
        self.assertIn("Scroll or swipe", showcase.select_one(".sarinc-device-instruction").get_text())
        self.assertEqual(showcase.select_one(".sarinc-desktop-frame .sarinc-browser-address").get_text(strip=True), "www.smallangelsrescue.org")
        for device, width, height in (("desktop", 475, 1144), ("tablet", 488, 1238), ("mobile", 129, 1376)):
            screen = showcase.select_one(f".sarinc-device-{device} .sarinc-device-screen")
            self.assertEqual(screen.get("role"), "region")
            self.assertEqual(screen.get("tabindex"), "0")
            self.assertIn("scroll", screen.get("aria-label"))
            image = screen.select_one("img")
            self.assertEqual(image["src"], f"/assets/sarinc-redesign-{device}.png")
            self.assertTrue(image.get("alt"))
            self.assertEqual((ROOT / image["src"].lstrip("/")).read_bytes()[16:24], width.to_bytes(4, "big") + height.to_bytes(4, "big"))
            self.assertIsNone(showcase.select_one(f".sarinc-device-{device} .sarinc-scroll-hint"))
        self.assertEqual(len(soup.find_all(string=lambda value: value and "💭 Reflection" in value)), 1)
        reflection = soup.select_one("section.takeaway .ww-copy")
        self.assertEqual(len(reflection.find_all("ul", recursive=False)), 1)
        self.assertEqual(len(reflection.select("ul > li")), 3)
        self.assertIsNone(reflection.select_one("li br"))
        homepage = soup.select_one(".sarinc-browser-figure")
        self.assertIsNotNone(homepage)
        self.assertEqual(homepage.select_one(".sarinc-browser-address").get_text(strip=True), "www.smallangelsrescue.org")
        image_url = homepage.select_one("img")["src"]
        self.assertEqual(urlsplit(image_url).path, "/assets/sarinc-original-homepage-window.png")
        self.assertEqual(homepage.figcaption.get_text(strip=True), "Original Small Angels Rescue homepage.")
        self.assertEqual(homepage.figcaption["class"], ["sarinc-centered-caption"])
        image = ROOT / "assets/sarinc-original-homepage-window.png"
        self.assertEqual(image.read_bytes()[16:24], (2080).to_bytes(4, "big") + (1380).to_bytes(4, "big"))
        self.assertIn("?v=" + hashlib.sha256(image.read_bytes()).hexdigest()[:12], image_url)
        provenance = json.loads((ROOT.parent / "content/sources/sarinc-original-homepage.json").read_text())
        self.assertEqual(provenance["archive_timestamp_utc"], "2020-02-14T11:30:09Z")
        self.assertEqual(provenance["asset_sha256"], hashlib.sha256(image.read_bytes()).hexdigest())
        source = ROOT.parent / provenance["reference_source_copy"]
        self.assertEqual(provenance["reference_source_sha256"], hashlib.sha256(source.read_bytes()).hexdigest())
        capture = ROOT.parent / provenance["rendered_screenshot"]
        self.assertEqual(provenance["rendered_screenshot_sha256"], hashlib.sha256(capture.read_bytes()).hexdigest())
        css = ROOT / "assets/sarinc.css"
        version = hashlib.sha256(css.read_bytes()).hexdigest()[:12]
        self.assertIsNotNone(soup.select_one(f'link[href="/assets/sarinc.css?v={version}"]'))
        self.assertIn("height: auto", css.read_text())
        self.assertIn("max-width: 640px", css.read_text())
        self.assertIn("figure.sarinc-competitive-analysis", css.read_text())
        self.assertEqual(len(soup.select("figure.sarinc-evidence.ww-evidence")), 6)
        self.assertIn(".ww-copy .sarinc-research-summary figcaption", css.read_text())
        self.assertIn("border-left: 3px solid #4830e6", css.read_text())
        self.assertIn("overflow-y: auto", css.read_text())
        self.assertIn("/assets/ww-iphone-frame.png?v=670717c1ac7d", css.read_text())

    def test_project_overlay_content_and_stylesheet_version(self):
        version = hashlib.sha256((ROOT / "assets/step-by-step.css").read_bytes()).hexdigest()[:12]
        for name in ("index.html", "latestprojects/index.html", "aboutme/index.html"):
            soup = BeautifulSoup((ROOT / name).read_text(), "html.parser")
            self.assertFalse(soup.select(".step-card-label"))
            self.assertIsNotNone(soup.select_one(
                f'link[href="/assets/step-by-step.css?v={version}"]'
            ))
            for card in soup.select(".project-wrapper > :is(a.project-img, .step-card)"):
                overlay = card.select_one(".project-img-overlay")
                for selector in (".project-title", ".product-description", ".project-type"):
                    self.assertTrue(overlay.select_one(selector).get_text(strip=True))
                self.assertFalse(card.select(".step-card-label"))
            step_card = soup.select_one(".step-card")
            self.assertIsNone(step_card.select_one(".step-coming-badge"))
            self.assertEqual(urlsplit(step_card.select_one("img")["src"]).path, "/assets/step-by-step-thumbnail.jpg")
        soup = BeautifulSoup((ROOT / "project/step-by-step/index.html").read_text(), "html.parser")
        self.assertIsNotNone(soup.select_one(f'link[href="/assets/step-by-step.css?v={version}"]'))
        css = (ROOT / "assets/step-by-step.css").read_text()
        self.assertIn("focus-visible", css)

    def test_step_by_step_case_study_content_and_media(self):
        soup = BeautifulSoup((ROOT / "project/step-by-step/index.html").read_text(), "html.parser")
        version = hashlib.sha256((ROOT / "assets/step-by-step-case-study.css").read_bytes()).hexdigest()[:12]
        self.assertIsNotNone(soup.select_one(f'link[href="/assets/step-by-step-case-study.css?v={version}"]'))
        self.assertEqual(urlsplit(soup.select_one(".step-hero-art img")["src"]).path, "/assets/step-by-step-hero.jpg")
        self.assertEqual(urlsplit(soup.select_one(".step-hero-art source[media]")["srcset"]).path, "/assets/step-by-step-hero-mobile.webp")
        self.assertEqual((soup.select_one(".step-hero-art img")["width"], soup.select_one(".step-hero-art img")["height"]), ("2400", "1350"))
        self.assertTrue((ROOT.parent / "content/sources/step-by-step-grok-scene.png").is_file())
        text = soup.select_one("main").get_text(" ", strip=True)
        for phrase in ("10 weeks", "26", "5 user interviews", "5 rounds", "75%", "Product designer"):
            self.assertIn(phrase, text)
        for obsolete in ("60%", "Opportunity:", "MY CONTRIBUTION"):
            self.assertNotIn(obsolete, text)
        self.assertEqual(len(soup.select(".step-insight")), 5)
        self.assertEqual(len(soup.select(".step-testing-item")), 3)
        testing_copy = soup.select(".step-testing-copy")
        self.assertEqual(
            [block.h3.get_text() for block in testing_copy],
            ["Make setup easier", "Give the screen space back", "Make the notification more engaging"],
        )
        self.assertEqual(
            [block.p.get_text() for block in testing_copy],
            [
                "Many participants found the customizable settings confusing, so we clarified the terminology and simplified the setup process.",
                "Some participants said the widget took up too much space. I redesigned it as a compact menu-bar countdown that stays available without covering the work area.",
                "Some participants might ignore static, generic notifications over time, so we animated the companion and let it move with them during breaks.",
            ],
        )
        for item in soup.select(".step-testing-item"):
            figures = item.select(".step-test-comparison figure")
            self.assertEqual(len(figures), 2)
            for stage, figure in zip(("Before", "After"), figures):
                self.assertTrue(figure.figcaption.get_text(strip=True).startswith(stage))
                self.assertNotIn("(detail)", figure.figcaption.get_text())
                self.assertNotIn("↗", figure.figcaption.get_text())
                media = figure.select_one("img, video")
                self.assertIsNotNone(media)
                if media.name == "img":
                    self.assertTrue(media.get("alt"))
                    self.assertTrue((ROOT / urlsplit(figure.a["href"]).path.lstrip("/")).is_file())
                else:
                    self.assertTrue(media.has_attr("controls"))
                    self.assertTrue(media.get("aria-label"))
                    self.assertTrue((ROOT / urlsplit(media["poster"]).path.lstrip("/")).is_file())
                    self.assertEqual([source["type"] for source in media.select("source")], ["video/webm", "video/mp4"])
        for number, item in enumerate(soup.select(".step-testing-item"), 1):
            video = item.select(".step-test-comparison figure")[1].select_one("video")
            self.assertIsNotNone(video)
            self.assertNotIn("autoplay", video.attrs)
            version = "-v2" if number in (1, 2) else ""
            self.assertEqual(
                [urlsplit(source["src"]).path for source in video.select("source")],
                [f"/assets/step-by-step-testing-{number:02}-after{version}.webm", f"/assets/step-by-step-testing-{number:02}-after{version}.mp4"],
            )
            if number in (1, 2):
                description = soup.select_one(f'#{video["aria-describedby"]}')
                self.assertIn("step-sr-only", description["class"])
                self.assertTrue(description.get_text(strip=True))
        countdown_after = soup.select(".step-testing-item")[1].select(".step-test-comparison figure")[1]
        self.assertEqual(
            urlsplit(countdown_after.video["poster"]).path,
            "/assets/step-by-step-testing-02-after-v2-poster.webp",
        )
        self.assertEqual((countdown_after.video["width"], countdown_after.video["height"]), ("896", "552"))
        self.assertIn("menu", countdown_after.video["aria-label"].lower())
        self.assertIn("saved", soup.select_one("#step-testing-01-summary").get_text().lower())
        self.assertIn("10 minutes", soup.select_one("#step-testing-02-summary").get_text())
        self.assertEqual(soup.select(".step-testing-item")[1].select("figure")[0].figcaption.contents[-1], "Moveable desktop widget")
        self.assertEqual(soup.select(".step-testing-item")[2].select("figure")[1].figcaption.contents[-1], "Attention-grabbing notifications")
        self.assertEqual(len(soup.select(".step-storyboards figure")), 2)
        self.assertEqual(len(soup.select(".step-reflection")), 3)
        video = soup.select_one(".step-video-wrap video")
        self.assertTrue(video.has_attr("controls"))
        self.assertEqual([source["type"] for source in video.select("source")], ["video/webm", "video/mp4"])
        self.assertEqual(
            [urlsplit(source["src"]).path for source in video.select("source")],
            ["/assets/step-by-step-whole-frame.webm", "/assets/step-by-step-whole-frame.mp4"],
        )
        self.assertEqual(urlsplit(video["poster"]).path, "/assets/step-by-step-whole-frame-poster.webp")
        self.assertEqual((video["width"], video["height"]), ("1920", "1080"))
        original = ROOT.parent / "content/sources/step-by-step-whole-frame-original.mp4"
        self.assertEqual(hashlib.sha256(original.read_bytes()).hexdigest(), "8f4bd981742755f315d68aa0a3d60eb37f6210a7fa4d22b7bda9ffd7ccfe209d")
        self.assertEqual(soup.select_one("#step-prototype").get_text(), "Our Refined Solution")
        prototype = soup.select_one("#step-prototype").find_parent("section")
        self.assertEqual(
            prototype.select_one(".step-lede").get_text(),
            "The focus timer and animated companion remind students to take movement breaks that can refresh their minds and relax their bodies.",
        )
        self.assertNotIn("Together", prototype.get_text())
        self.assertNotIn("encouragement from friends", prototype.get_text().lower())
        self.assertIsNone(prototype.select_one(".step-prototype-meta, #step-video-description"))
        self.assertNotIn("Silent prototype walkthrough", prototype.get_text())
        for value in [video["poster"], *(source["src"] for source in video.select("source"))]:
            url = urlsplit(value)
            digest = hashlib.sha256((ROOT / url.path.lstrip("/")).read_bytes()).hexdigest()[:12]
            self.assertEqual(url.query, f"v={digest}")
        self.assertIsNone(soup.select_one(".step-transcript, details"))
        for description_id in video["aria-describedby"].split():
            self.assertTrue(soup.select_one(f"#{description_id}").get_text(strip=True))
        summary = soup.select_one("#step-video-summary")
        self.assertIn("step-sr-only", summary["class"])
        self.assertIn("Silent video summary:", summary.get_text())
        self.assertIn("movement break", summary.get_text())
        self.assertIsNone(soup.select_one('a[href="https://claude.ai/artifact/AFtiFy5RMGZVCjZRev1MXD"]'))
        for element in soup.select("main img, main video source"):
            src = element.get("src", "")
            self.assertTrue((ROOT / urlsplit(src).path.lstrip("/")).is_file(), src)
        for element in soup.select(".step-testing-item [src], .step-testing-item [href], .step-testing-item [poster]"):
            for attribute in ("src", "href", "poster"):
                value = element.get(attribute, "")
                if not value.startswith("/assets/step-by-step-testing-"):
                    continue
                url = urlsplit(value)
                digest = hashlib.sha256((ROOT / url.path.lstrip("/")).read_bytes()).hexdigest()[:12]
                self.assertEqual(url.query, f"v={digest}")
        self.assertNotIn("coming soon", text.lower())

    def test_step_by_step_reveals_are_progressive_and_accessible(self):
        soup = BeautifulSoup((ROOT / "project/step-by-step/index.html").read_text(), "html.parser")
        asset = ROOT / "assets/step-by-step-reveal.js"
        version = hashlib.sha256(asset.read_bytes()).hexdigest()[:12]
        self.assertIsNotNone(soup.select_one(f'script[src="/assets/step-by-step-reveal.js?v={version}"][defer]'))
        self.assertFalse(soup.select(".step-reveal--pending"))
        script = asset.read_text()
        for safety in ("IntersectionObserver", "prefers-reduced-motion: reduce", "focusin", "hashchange", "observer.unobserve", "observer.disconnect"):
            self.assertIn(safety, script)
        self.assertIn('document.querySelector(".step-case")', script)
        css = (ROOT / "assets/step-by-step-case-study.css").read_text()
        self.assertIn("transform: translateX(-80px)", css)
        self.assertIn("transform: translateX(-16px)", css)
        self.assertIn("transition: transform 800ms ease", css)
        self.assertIn("@media print, (prefers-reduced-motion: reduce)", css)

    def test_step_by_step_mockups_are_cache_versioned(self):
        for name in ("index.html", "latestprojects/index.html", "aboutme/index.html", "project/step-by-step/index.html"):
            soup = BeautifulSoup((ROOT / name).read_text(), "html.parser")
            selector = ".step-hero-art img, .step-hero-art source" if name.startswith("project/") else ".step-card > img.project-img"
            for image in soup.select(selector):
                if image.name == "img":
                    self.assertIn("handmade purple companion", image["alt"])
                urls = [image.get("src", "")]
                urls += [part.strip().split()[0] for part in image.get("srcset", "").split(",") if part.strip()]
                for url in filter(None, urls):
                    parsed = urlsplit(url)
                    version = hashlib.sha256((ROOT / parsed.path.lstrip("/")).read_bytes()).hexdigest()[:12]
                    self.assertEqual(parsed.query, f"v={version}", url)

    def test_step_by_step_physical_companion_sources(self):
        manifest = json.loads((ROOT.parent / "content/sources/step-by-step-physical-companion.json").read_text())
        files = manifest["files"]
        self.assertEqual(files["step-by-step-physical-companion-photo.png"]["sha256"], "5349315341a57ac16e16c7f01ad518394c5edbe7f2ab7b428b2ecfed014542ea")
        for item in files.values():
            self.assertEqual(hashlib.sha256((ROOT.parent / item["path"]).read_bytes()).hexdigest(), item["sha256"])
        renderer = (ROOT.parent / "tools/render_step_library_mockup.py").read_text()
        self.assertIn("step-by-step-physical-companion-photo.png", renderer)
        self.assertIn("step-by-step-physical-companion-mask.png", renderer)

    def test_step_by_step_revised_copy_and_research_structure(self):
        soup = BeautifulSoup((ROOT / "project/step-by-step/index.html").read_text(), "html.parser")
        self.assertEqual(
            soup.select_one(".step-intro-copy").get_text(),
            "A dashboard with a menu-bar timer and a physical and virtual companion to help college students build small movement breaks into their sedentary lifestyles.",
        )
        self.assertIsNone(soup.select_one(".step-definition"))
        self.assertNotIn("In this project, I define sedentary time", soup.get_text())
        facts = soup.select(".step-project-facts > div")
        self.assertEqual(facts[0].dd.get_text(), "Product designer, part of a team of 4 designers")
        self.assertEqual(facts[1].dt.get_text(), "Research Methods")
        self.assertEqual(facts[1].dd.get_text(), "Desk Research, Survey, Ethnography, and User Interviews")
        self.assertEqual(soup.select_one("#step-challenge").get_text(), "The challenge for college students")
        challenge = soup.select_one("#step-challenge").find_parent("section")
        self.assertEqual(
            challenge.select_one(".step-lede").get_text(),
            "College life often involves prolonged periods of sitting. Students use different fitness apps that offer stand reminders, but they are less likely to read them or act on them (O’Dolan et al., 2018). We started with a broad question about building walking and stretching habits, then narrowed our focus to college students and the routines that shape their days.",
        )
        self.assertIsNone(challenge.select_one(".step-stat, .step-problem-grid"))
        self.assertEqual(
            challenge.blockquote.get_text(),
            "How might we make it easier for college students with sedentary lifestyles to incorporate and sustain movement breaks in their daily routines?",
        )
        self.assertEqual(soup.select_one("#step-research").get_text(), "Quantitative and qualitative research to understand students’ lives")
        research = soup.select_one("#step-research").find_parent("section")
        self.assertIn(
            "Desk research highlights that sedentary time has increased among university students over the last 10 years, with students spending over 7 hours per day being sedentary. We wanted to understand what that experience looked like at UW.",
            research.get_text(" ", strip=True),
        )
        evidence = research.select_one(".step-research-counts").find_next_sibling()
        self.assertEqual(evidence.name, "figure")
        self.assertIsNone(evidence.find_parent("details"))
        self.assertEqual(evidence.img["src"], "/assets/step-by-step-affinity-map.webp")
        self.assertEqual(evidence.a["href"], evidence.img["src"])
        self.assertEqual(evidence.a["target"], "_blank")
        self.assertIn("noopener", evidence.a["rel"])
        self.assertEqual(
            evidence.figcaption.get_text(),
            "I suggested using FigJam AI to help categorize the research responses within our time constraints.",
        )
        synthesis = evidence.find_next_sibling()
        self.assertEqual(synthesis.name, "h3")
        self.assertEqual(synthesis.get_text(), "Five takeaways shaped the direction of our design:")
        self.assertIn("step-insights", synthesis.find_next_sibling()["class"])
        expected_sources = [
            ["Interview"],
            ["Ethnography", "Interview"],
            ["Survey", "Interview"],
            ["Desk Research", "Interview"],
            ["Ethnography", "Survey"],
        ]
        findings = research.select(".step-insight")
        self.assertEqual(
            [f.select_one(".step-requirement").get_text(" ", strip=True) for f in findings],
            [
                "Design requirement: Remind students that movement breaks can relax their bodies and clear their minds.",
                "Design requirement: Suggest short, discreet movements of five minutes or less.",
                "Design requirement: Offer timely cues to take a break before they experience physical discomfort.",
                "Design requirement: Provide noticeable reminders and adjustable break frequency and duration.",
                "Design requirement: Use task transitions as cues without disrupting their workflow.",
            ],
        )
        for number, (finding, sources) in enumerate(zip(findings, expected_sources), 1):
            self.assertTrue(finding.h3.get_text().startswith(f"Finding {number:02} · "))
            self.assertEqual(finding.select_one(".step-requirement strong").get_text(), "Design requirement:")
            self.assertEqual([li.get_text() for li in finding.select(".step-insight-sources li")], sources)
            for label in finding.select(".step-insight-sources li"):
                slug = label.get_text().lower().replace(" ", "-")
                self.assertIn(f"step-source--{slug}", label["class"])
            self.assertIs(finding.select_one(".step-requirement").find_next_sibling(), finding.select_one(".step-insight-sources"))
        self.assertEqual(
            findings[0].h3.get_text(),
            "Finding 01 · Movement breaks can refresh the mind",
        )
        self.assertEqual(
            findings[0].p.get_text(),
            "A few students found that movement breaks refreshed their minds and relaxed their bodies.",
        )
        self.assertEqual(
            findings[0].select_one(".step-requirement").get_text(" ", strip=True),
            "Design requirement: Remind students that movement breaks can relax their bodies and clear their minds.",
        )
        self.assertEqual(
            findings[1].p.get_text(),
            "A few students studying in public feel self-conscious about moving or worry about their belongings, limiting their breaks.",
        )
        self.assertIn(
            "Offer timely cues to take a break before they experience physical discomfort.",
            findings[2].select_one(".step-requirement").get_text(),
        )
        self.assertEqual(findings[3].h3.get_text(), "Finding 04 · No breaks while focusing")
        self.assertIn(
            "Provide noticeable reminders and adjustable break frequency and duration.",
            findings[3].select_one(".step-requirement").get_text(),
        )
        self.assertEqual(soup.select_one("#step-ideas").get_text(), "Using sketches to bring ideas to life")
        self.assertEqual(
            soup.select_one("#step-ideas").find_parent("section").select_one(".step-lede").get_text(),
            "We used storyboards to explore how movement breaks could fit into different study routines before sketching how a companion and widget might work together.",
        )
        self.assertIn("These early concepts helped the team understand my ideas.", soup.select_one(".step-concept").get_text())
        self.assertEqual(soup.select_one(".step-concept .step-spoiler").get_text(), "Spoiler alert: I’ll explain why the widget isn’t in our final solution.")
        self.assertEqual(soup.select(".step-testing-number")[1].get_text(), "02 / MENU-BAR COUNTDOWN")
        css = (ROOT / "assets/step-by-step-case-study.css").read_text() + (ROOT / "assets/case-study-header.css").read_text()
        self.assertNotIn(".step-definition", css)

        requirement_style = css.split(".step-insight .step-requirement {", 1)[1].split("}", 1)[0]
        self.assertIn("border-left: 3px solid var(--step-purple)", requirement_style)
        self.assertIn("background: #f5f3ff", requirement_style)
        self.assertIn("display: block", css.split(".step-requirement > strong {", 1)[1].split("}", 1)[0])
        self.assertEqual(len(soup.select(".step-insight .step-requirement")), 5)
        self.assertEqual(len(soup.select(".dotted-pattern.step-dots-side, .dotted-pattern.step-dots-heading")), 3)
        self.assertIn("step-dots-right", soup.select_one(".step-introduction")["class"])
        self.assertIn("step-dots-left", soup.select_one("#step-ideas").find_parent("section")["class"])
        self.assertIn("step-section-heading--dots", soup.select_one("#step-reflection").parent["class"])
        self.assertIn(".step-insight-sources", css)
        for slug in ("ethnography", "interview", "survey", "desk-research"):
            self.assertIn(f".step-source--{slug}", css)
        self.assertIn("height: auto", css.split(".step-hero-art img {", 1)[1].split("}", 1)[0])
        self.assertNotIn("min(64vw, 660px)", css)
        self.assertNotIn("max-height: 610px", css)

    def assert_shared_case_header(self, soup, slug):
        self.assertIsNone(soup.select_one("header.section.top"))
        self.assertIsNotNone(soup.select_one(".step-case .step-hero-art picture img"))
        self.assertGreaterEqual(len(soup.select(".step-project-facts > div")), 4)
        self.assertIsNotNone(soup.select_one(".step-kicker"))
        hv = hashlib.sha256((ROOT / "assets/case-study-header.css").read_bytes()).hexdigest()[:12]
        self.assertIsNotNone(soup.select_one(f'link[href="/assets/case-study-header.css?v={hv}"]'))
        for suffix in (".jpg", ".webp", "-1600.webp", "-mobile.webp"):
            self.assertTrue((ROOT / f"assets/{slug}-hero{suffix}").exists())

    def test_women_wilderness_uses_shared_case_header(self):
        soup = BeautifulSoup((ROOT / "project/womens-wilderness/index.html").read_text(), "html.parser")
        self.assert_shared_case_header(soup, "womens-wilderness")

    def test_step_by_step_reading_measure_and_copy_polish(self):
        soup = BeautifulSoup((ROOT / "project/step-by-step/index.html").read_text(), "html.parser")
        text = soup.select_one("main").get_text(" ", strip=True)
        self.assertNotIn("Ethnographic Studies", text)
        self.assertEqual(
            [(card.strong.get_text(), card.span.get_text()) for card in soup.select(".step-research-count")],
            [("6 hours", "of ethnography"), ("26", "survey participants"), ("5", "user interviews")],
        )
        self.assertEqual(
            [urlsplit(card.select_one(".step-research-thumbnail")["src"]).path for card in soup.select(".step-research-count")],
            [
                "/assets/step-by-step-research-ethnography.webp",
                "/assets/step-by-step-research-survey.webp",
                "/assets/step-by-step-research-interviews.webp",
            ],
        )
        for card in soup.select(".step-research-card"):
            self.assertEqual([child.name for child in card.find_all(recursive=False)], ["p", "img"])
        self.assertTrue((ROOT.parent / "content/sources/step-by-step-research-reference.png").is_file())
        reference = ROOT.parent / "content/sources/step-by-step-compact-research-reference.png"
        self.assertEqual(hashlib.sha256(reference.read_bytes()).hexdigest(), "2905ac5b9023a69288f5d71923e282a3d172ea7183ccc417ad09c8d277680fae")
        observation = ROOT.parent / "content/sources/step-by-step-ethnography-original.jpg"
        self.assertEqual(hashlib.sha256(observation.read_bytes()).hexdigest(), "84a18b094a28f7a3795fe9408316046818960b4986a2c286b347a3d3371dd8c6")
        photo = soup.select_one(".step-research-count--ethnography .step-research-thumbnail")
        self.assertEqual((photo["width"], photo["height"]), ("1200", "900"))
        self.assertEqual(len(soup.select(".step-research-thumbnail")), 3)
        self.assertEqual(len(soup.select(".step-research-companion")), 0)
        for image in soup.select(".step-research-counts img"):
            url = urlsplit(image["src"])
            digest = hashlib.sha256((ROOT / url.path.lstrip("/")).read_bytes()).hexdigest()[:12]
            self.assertEqual(url.query, f"v={digest}")
        testing = soup.select_one("#step-testing").find_parent("section")
        self.assertEqual(
            testing.h2.get_text(),
            "We iterated on our design after 5 rounds of usability testing",
        )
        self.assertIsNone(testing.select_one(".step-lede"))
        self.assertEqual(len(testing.select(".step-testing-grid > .step-testing-item")), 3)
        self.assertNotIn("04 / COMMUNITY", testing.get_text())
        self.assertNotIn("Clarify the social features", testing.get_text())
        self.assertNotIn("Across five rounds", text)
        self.assertNotIn("Read the walkthrough", text)
        self.assertEqual(soup.select_one(".step-spoiler strong").get_text(), "Spoiler alert:")
        css = (ROOT / "assets/step-by-step-case-study.css").read_text() + (ROOT / "assets/case-study-header.css").read_text()
        evidence_style = css.split(".step-research-evidence {", 1)[1].split("}", 1)[0]
        map_width = re.search(r"max-width:\s*(\d+)px", evidence_style)
        self.assertIsNotNone(map_width)
        self.assertLess(int(map_width.group(1)), 1120)
        group_style = css.split(".step-testing-grid {", 1)[1].split("}", 1)[0]
        item_style = css.split(".step-testing-item {", 1)[1].split("}", 1)[0]
        self.assertNotIn("border:", group_style)
        self.assertNotIn("border:", item_style)
        divider_style = css.split(".step-testing-item + .step-testing-item {", 1)[1].split("}", 1)[0]
        self.assertIn("border-top:", divider_style)
        self.assertIn("--step-reading-width: 1120px;", css)
        self.assertIn(
            ".step-case .step-shell > p,\n.step-case .step-question,\n"
            ".step-case .step-intro-copy "
            "{ max-width: var(--step-reading-width); }",
            css,
        )
        for selector in (".step-insight p", ".step-testing-item p", ".step-reflection p"):
            self.assertNotIn("max-width", css.split(f"{selector} {{", 1)[1].split("}", 1)[0])
        spoiler_style = css.split(".step-concept .step-spoiler {", 1)[1].split("}", 1)[0]
        self.assertIn("border-left: 3px solid var(--step-purple)", spoiler_style)
        self.assertIn("background: #eee8fc", spoiler_style)
        self.assertIn(".step-sr-only { position: absolute;", css)
        self.assertNotIn(".step-transcript", css)

    def test_womens_wilderness_revised_case_study(self):
        soup = BeautifulSoup((ROOT / "project/womens-wilderness/index.html").read_text(), "html.parser")
        text = soup.get_text(" ", strip=True)
        for phrase in (
            "Women’s Wilderness has offered outdoor courses for girls, women, and LGBTQ+ people in Colorado since 1998",
            "collaborated with four other UX researchers",
            "Through research, we identified opportunities to:",
            "Clarify program labels",
            "Improve program filtering",
            "Communicate registration availability clearly",
            "searching for a specific program and event",
            "Activity overview cards highlight essential program details",
            "six usability interviews with women in Colorado",
            "FAQ – Adult Courses",
            "consistent terminology",
            "activity, age, and program-type filters",
            "cancellation waitlist",
            "completed events or passed deadlines",
            "notifications about future dates",
            "The pro bono client was highly satisfied with the UX research report",
            "Kriste + Women’s Wilderness",
            "We did not conduct follow-up usability testing",
        ):
            self.assertIn(phrase, text)
        self.assertEqual(len(soup.select(".ww-comparison > li")), 3)
        self.assertEqual([h.get_text() for h in soup.select("#challenge .ww-limitation h3")], ["Compare more organizations", "Include parents", "Test the recommendations"])
        self.assertEqual(len(soup.select("#challenge .ww-limitation p")), 3)
        self.assertEqual(len(soup.select(".ww-finding h3")), 3)
        self.assertEqual(soup.select_one("#challenge h2").get_text(strip=True), "Limitations")
        client_heading = soup.select_one("#client-response")
        self.assertEqual(client_heading.name, "h2")
        process_container = soup.select_one(".design-process")
        self.assertIs(client_heading.parent.parent, process_container)
        self.assertIs(soup.select_one("#findings").parent.parent, process_container)
        self.assertIs(soup.select_one("#user-interviews").parent.parent, process_container)
        self.assertIsNotNone(soup.select_one(".page-wrapper #challenge"))
        self.assertIsNotNone(client_heading.parent.find_next_sibling("div", class_="ww-copy").select_one("blockquote"))
        self.assertIsNotNone(soup.h1)
        for obsolete in ("Age Range:", "Cost Clarity", "Number of Participants", "Involvement - Volunteering"):
            self.assertNotIn(obsolete, text)
        self.assertNotIn("***", text)
        self.assertNotIn("Graphics/ video??", text)
        self.assertNotIn("GIF to", text)
        self.assertTrue((ROOT.parent / "content/sources/womens-wilderness-case-study.pdf").is_file())

    def test_womens_wilderness_evidence_and_links(self):
        soup = BeautifulSoup((ROOT / "project/womens-wilderness/index.html").read_text(), "html.parser")
        version = hashlib.sha256((ROOT / "assets/womens-wilderness.css").read_bytes()).hexdigest()[:12]
        self.assertIsNotNone(soup.select_one(f'link[href="/assets/womens-wilderness.css?v={version}"]'))
        self.assertEqual(len(soup.select(".ww-evidence")), 5)
        for figure in soup.select(".ww-evidence"):
            classes = figure.get("class", [])
            if "ww-program-previews" in classes:
                self.assertIsNone(figure.find("figcaption", recursive=False))
                self.assertEqual(len(figure.select("img")), 2)
            elif any(name in classes for name in ("ww-naming-comparison", "ww-filter-comparison", "ww-registration-comparison")):
                self.assertIsNone(figure.find("figcaption", recursive=False))
                self.assertTrue(figure.get("aria-label"))
            else:
                self.assertTrue(figure.figcaption.get_text(strip=True))
            for image in figure.select("img"):
                if image.find_parent(attrs={"aria-hidden": "true"}):
                    continue
                self.assertTrue(image["alt"])
                self.assertIn("width", image.attrs)
                self.assertIn("height", image.attrs)
        captions = " ".join(f.get_text() for f in soup.select(".ww-evidence figcaption"))
        self.assertIsNotNone(soup.select_one(".ww-filter-comparison .ww-filter-proposed"))
        self.assertNotIn("This is a recommendation concept, not evidence of implementation.", captions)
        for link in soup.select('a[target="_blank"]'):
            self.assertIn("noopener", link.get("rel", []))
        visit = next(a for a in soup.select("a") if "Visit Website" in a.get_text())
        self.assertEqual(visit["href"], "https://womenswilderness.org/")
        previous = next(a for a in soup.select(".project-page a") if a.get_text(strip=True) == "Prev Project")
        self.assertEqual(previous["href"], "/project/step-by-step")

    def test_womens_wilderness_registration_screens_are_paired_at_matching_size(self):
        soup = BeautifulSoup((ROOT / "project/womens-wilderness/index.html").read_text(), "html.parser")
        figure = soup.select_one(".ww-registration-comparison")
        self.assertIsNotNone(figure)
        screens = figure.select(".ww-registration-screens > .ww-registration-screen")
        self.assertEqual(len(screens), 2)
        self.assertEqual(
            [screen.select_one(".ww-evidence-label").get_text(strip=True) for screen in screens],
            ["Original program cards", "Proposed availability label"],
        )
        self.assertIsNone(figure.select_one(".ww-evidence-grid"))
        hashes = (
            "9ed660d118d7a6119b37c7f7cc2427bd7860d96792f0fcad3224348a4fd1f4bc",
            "eb1828e433788789cb656f4c44ba23f039189c2f7c514057b05c3f6d69e8f2f8",
        )
        dimensions = []
        for screen, filename, digest in zip(
            screens,
            ("ww-registration-original.png", "ww-registration-proposal.png"),
            hashes,
        ):
            self.assertIsNone(screen.select_one(".ww-browser-frame"))
            image = screen.select_one("img.ww-registration-image")
            self.assertEqual(Path(image["src"].split("?")[0]).name, filename)
            self.assertEqual(image.parent["href"], image["src"])
            self.assertEqual((image["width"], image["height"]), ("1440", "800"))
            source = ROOT / "assets" / filename
            self.assertEqual(source.read_bytes()[16:24], (1440).to_bytes(4, "big") + (800).to_bytes(4, "big"))
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), digest)
            dimensions.append((image["width"], image["height"]))
        self.assertEqual(dimensions[0], dimensions[1])
        css = (ROOT / "assets/womens-wilderness.css").read_text()
        self.assertRegex(
            css,
            r"\.ww-registration-screens\s*\{\s*display:\s*grid;\s*grid-template-columns:\s*repeat\(2,\s*minmax\(0,\s*1fr\)\);\s*gap:\s*18px;",
        )
        self.assertIn(".ww-copy .ww-evidence .ww-registration-screen img", css)
        self.assertRegex(css, r"\.ww-copy \.ww-evidence \.ww-registration-screen img\s*\{[^}]*width:\s*100%;[^}]*max-height:\s*none;")
        self.assertIsNone(figure.find("figcaption", recursive=False))

    def test_womens_wilderness_background_refinements(self):
        soup = BeautifulSoup((ROOT / "project/womens-wilderness/index.html").read_text(), "html.parser")
        background = soup.select(".ww-copy")[0]
        paragraphs = background.find_all("p", recursive=False)
        self.assertEqual(
            soup.select_one("#overview h2").get_text(),
            "Do you notice that boys tend to participate in outdoor activities more than girls?",
        )
        self.assertIn("face financial barriers or feel scrutinized in outdoor spaces", paragraphs[0].get_text())
        self.assertEqual(paragraphs[1].get_text(), "Over one month, I collaborated with four other UX researchers to answer:")
        self.assertEqual(
            background.select_one(".ww-research-question").get_text(),
            "How might we help visitors easily discover outdoor programs that align with their interests while navigating the Women’s Wilderness website?",
        )
        self.assertEqual(paragraphs[3].get_text(), "Through research, we identified opportunities to:")
        self.assertEqual(
            soup.select_one(".design-process > .section-title-wrapper h2").get_text(),
            "Comparing how women’s outdoor nonprofits design program and event discovery workflows",
        )
        self.assertNotIn("The process involved", background.get_text())
        self.assertNotIn(
            "Program previews captured during the competitive review.",
            soup.get_text(),
        )

    def test_womens_wilderness_interview_topics_are_plain_text(self):
        soup = BeautifulSoup((ROOT / "project/womens-wilderness/index.html").read_text(), "html.parser")
        interview_copy = soup.select_one("#user-interviews").parent.find_next_sibling("div", class_="ww-copy")
        topics = interview_copy.find("ol", recursive=False)
        self.assertEqual([item.get_text(strip=True) for item in topics.select("li")], [
            "Site navigation and other information exploration",
            "Activities and programs discovery",
            "Activity Registration",
        ])
        self.assertEqual(len(topics.select("a")), 0)
        self.assertIsNone(soup.select_one("#ww-topic-navigation"))
        self.assertIsNone(soup.select_one(".ww-topic-note"))
        self.assertEqual(soup.select_one("#user-interviews").get_text(), "Understanding Users Through Usability Interviews")
        self.assertEqual(soup.select_one("#user-interviews").name, "h2")
        paragraphs = interview_copy.find_all("p", recursive=False)
        self.assertIn("Our competitive analysis revealed challenges in how visitors find outdoor programs", paragraphs[0].get_text())
        self.assertEqual(paragraphs[1].get_text(), "We focused on three key areas:")

    def test_womens_wilderness_data_trends_synthesis(self):
        soup = BeautifulSoup((ROOT / "project/womens-wilderness/index.html").read_text(), "html.parser")
        color = soup.select_one(".ww-color-coded")
        trends = soup.select_one(".ww-data-trends")
        self.assertIs(color.find_next_sibling(), trends)
        group = soup.select_one(".ww-synthesis")
        self.assertIs(color.parent, group)
        self.assertIs(trends.parent, group)
        self.assertEqual(group.parent.parent.find_next_sibling().select_one("#findings").get_text(), "Recommendation to Improve Program Discovery")
        self.assertIsNotNone(soup.select_one(".ww-synthesis-layout .ww-synthesis-copy"))
        self.assertEqual(soup.select_one(".ww-synthesis-note").get_text(), "Select an image to view it full size.")
        self.assertEqual(len(group.select(":scope > figure")), 2)
        self.assertEqual(len(group.select(".ww-evidence")), 0)
        self.assertEqual(
            color.figcaption.get_text(),
            "The color-coded interview responses and category legend helped us identify participants who expressed similar thoughts, actions, or feelings.",
        )
        image = trends.img
        self.assertEqual((image["width"], image["height"]), ("1007", "617"))
        self.assertEqual(image["loading"], "lazy")
        self.assertTrue(image["alt"])
        self.assertEqual(image.parent["href"], image["src"])
        self.assertEqual(image.parent["target"], "_blank")
        metadata = json.loads((ROOT.parent / "content/sources/womens-wilderness-data-trends.json").read_text())
        asset = ROOT.parent / metadata["asset"]
        digest = hashlib.sha256(asset.read_bytes()).hexdigest()
        self.assertEqual(digest, metadata["sha256"])
        self.assertEqual(digest, "94884cf7759dfbc3413055250fae7a0198a05e730f66e73754425ed9644d2b74")
        self.assertEqual(image["src"], "/assets/ww-data-trends.png?v=" + digest[:12])
        self.assertTrue(trends.figcaption.get_text(strip=True))

    def test_womens_wilderness_transparent_phone_previews(self):
        soup = BeautifulSoup((ROOT / "project/womens-wilderness/index.html").read_text(), "html.parser")
        metadata = json.loads((ROOT.parent / "content/sources/womens-wilderness-transparent-previews.json").read_text())
        images = soup.select(".ww-program-previews img")
        self.assertEqual(len(images), 2)
        grid = soup.select_one(".ww-program-previews .ww-evidence-grid")
        self.assertIsNotNone(grid)
        self.assertEqual(len(grid.select(":scope > .ww-evidence-item")), 2)
        css = (ROOT / "assets/womens-wilderness.css").read_text()
        self.assertRegex(
            css,
            r"\.ww-evidence-grid\s*\{\s*display:\s*grid;\s*grid-template-columns:\s*repeat\(2,\s*minmax\(0,\s*1fr\)\)",
        )
        self.assertRegex(
            css,
            r"\.ww-evidence-phones\s*\{\s*grid-template-columns:\s*repeat\(2,\s*minmax\(0,\s*1fr\)\)",
        )
        for image, entry in zip(images, metadata["assets"]):
            source = ROOT.parent / entry["source"]
            output = ROOT.parent / entry["output"]
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), entry["source_sha256"])
            digest = hashlib.sha256(output.read_bytes()).hexdigest()
            self.assertEqual(digest, entry["output_sha256"])
            yellow = ROOT / "assets" / output.name.replace("-transparent.png", "-yellow.png")
            yellow_digest = hashlib.sha256(yellow.read_bytes()).hexdigest()
            self.assertEqual(image["src"], "/assets/" + yellow.name + "?v=" + yellow_digest[:12])
            self.assertEqual(image.parent["href"], image["src"])
            from PIL import Image, ImageChops, ImageDraw
            x, y, right, bottom = entry["annotation_source_bbox_half_open"]
            with Image.open(yellow) as annotated, Image.open(output) as reference:
                self.assertEqual(annotated.getpixel((x, y)), (170, 130, 0, 255))
                self.assertTrue(all(annotated.getpixel((x + i, y + 25)) == (170, 130, 0, 255) for i in range(6)))
                mask = Image.new("L", annotated.size)
                ImageDraw.Draw(mask).rectangle((x, y, right - 1, bottom - 1), outline=255, width=6)
                outside = ImageChops.invert(mask)
                for channel in ImageChops.difference(annotated, reference).split():
                    self.assertIsNone(ImageChops.multiply(channel, outside).getbbox())
            self.assertEqual((image["width"], image["height"]), ("530", "905"))
            self.assertEqual(output.read_bytes()[25], 6)  # PNG RGBA, not a white matte.
            self.assertEqual(entry["checks"]["all_four_corner_alpha"], 0)
            self.assertGreater(entry["checks"]["enclosed_original_pure_white_pixels_retained_opaque"], 10000)
            self.assertEqual(entry["checks"]["complete_original_annotation_pixels_retained_exactly"], 8472)

    def test_womens_wilderness_naming_comparison(self):
        from PIL import Image
        soup = BeautifulSoup((ROOT / "project/womens-wilderness/index.html").read_text(), "html.parser")
        figure = soup.select_one("#finding-site-navigation").find_next("figure")
        self.assertIn("ww-naming-comparison", figure["class"])
        self.assertEqual(len(figure.select("video")), 0)
        self.assertEqual(figure.parent.find_next_sibling().select_one("h3")["id"], "finding-program-discovery")
        self.assertEqual([label.get_text(strip=True) for label in figure.select(".ww-evidence-label")], ["Original", "Proposed"])
        images = figure.select(".ww-naming-screen img")
        self.assertEqual(len(images), 2)
        self.assertEqual([Path(urlsplit(image["src"]).path).name for image in images], [
            "ww-naming-original-still.png", "ww-naming-proposed-still.png",
        ])
        sizes = []
        for image in images:
            self.assertTrue(image.get("alt"))
            self.assertEqual(image.parent["href"], image["src"])
            path = ROOT / urlsplit(image["src"]).path.lstrip("/")
            self.assertEqual(urlsplit(image["src"]).query, "v=" + hashlib.sha256(path.read_bytes()).hexdigest()[:12])
            with Image.open(path) as source:
                sizes.append(source.size)
                self.assertEqual((int(image["width"]), int(image["height"])), source.size)
        self.assertEqual(sizes[0], sizes[1])
        self.assertGreaterEqual(sizes[0][0], 600)
        stills = json.loads((ROOT.parent / "content/sources/womens-wilderness-naming-stills.json").read_text())
        self.assertEqual(stills["capture"]["verified_visible_menu"], stills["capture"]["expected_historical_menu"])
        self.assertTrue(stills["capture"]["validation"]["faq_and_other_navigation_pixels_identical"])
        self.assertFalse(stills["capture"]["validation"]["website_raster_upsampling"])
        for item in stills["outputs"]:
            self.assertEqual(hashlib.sha256((ROOT.parent / item["path"]).read_bytes()).hexdigest(), item["sha256"])
            self.assertEqual(hashlib.sha256((ROOT.parent / item["frozen_capture"]).read_bytes()).hexdigest(), item["capture_sha256"])
        self.assertEqual(hashlib.sha256((ROOT.parent / "tools/render_naming_stills.py").read_bytes()).hexdigest(), stills["renderer_sha256"])
        self.assertIsNone(figure.find("figcaption", recursive=False))
        css = (ROOT / "assets/womens-wilderness.css").read_text()
        self.assertRegex(css, r"\.ww-naming-screens\s*\{[^}]*grid-template-columns:\s*repeat\(2,\s*minmax\(0,\s*1fr\)\)")
        self.assertIn(".ww-naming-screens { grid-template-columns: minmax(0, 228px);", css)
        self.assertRegex(css, r"\.ww-copy \.ww-evidence \.ww-naming-screen img\s*\{[^}]*max-height:\s*300px")
        self.assertRegex(css, r"\.ww-copy \.ww-comparison :is\(figure, \.ww-evidence-item\) img\s*\{[^}]*max-height:\s*300px")
        metadata = json.loads((ROOT.parent / "content/sources/womens-wilderness-naming-comparison.json").read_text())
        self.assertEqual(metadata["labels"], ["Original", "Proposed"])
        self.assertEqual(metadata["timing"]["frames"], 868)
        self.assertEqual(metadata["timing"]["fps"], 30)
        for item in metadata["outputs"]:
            path = ROOT.parent / item["path"]
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), item["sha256"])
        media = json.loads((ROOT.parent / "content/sources/womens-wilderness-naming-media.json").read_text())
        self.assertEqual(media["changes"], {
            "PARTNERSHIP & CUSTOM PROGRAMS": "PARTNERSHIP & CUSTOM COURSES",
            "ADULT PROGRAMS": "ADULT COURSES",
            "YOUTH PROGRAMS": "YOUTH COURSES",
            "All Adult Programs": "All Adult Courses",
            "All Youth Programs": "All Youth Courses",
        })
        self.assertEqual(media["validation"]["frames_compared"], 868)
        for key in ("original_website_changed_frames", "proposed_pixels_outside_changed_labels", "faq_changed_frames"):
            self.assertEqual(media["validation"][key], [])
        renderer = ROOT.parent / "content/sources/render-womens-wilderness-naming.py"
        self.assertEqual(hashlib.sha256(renderer.read_bytes()).hexdigest(), media["renderer_sha256"])
        annotation = ROOT.parent / metadata["annotations"]["path"]
        self.assertEqual(hashlib.sha256(annotation.read_bytes()).hexdigest(), metadata["annotations"]["sha256"])
        highlights = json.loads(annotation.read_text())
        self.assertEqual(highlights["output"]["frames"], 868)
        self.assertEqual(highlights["style"]["outline_width_px"], 6)
        self.assertEqual(highlights["style"]["outline_rgb"], [255, 218, 0])
        for key in ("original_input_unmodified", "proposed_input_unmodified", "all_input_frames_retained",
                    "unchanged_frames_pixel_identical", "browser_chrome_pixel_identical",
                    "changed_word_foreground_pixel_identical"):
            self.assertTrue(highlights["invariants"][key])
        self.assertEqual(len(highlights["highlight_frames_by_label"]), 5)
        self.assertIn("outlined in yellow", images[1]["alt"])

    def test_womens_wilderness_hiking_filter_animation(self):
        soup = BeautifulSoup((ROOT / "project/womens-wilderness/index.html").read_text(), "html.parser")
        figure = soup.select_one(".ww-filter-comparison")
        css = (ROOT / "assets/womens-wilderness.css").read_text()
        self.assertIn(".ww-copy .ww-finding .ww-filter-comparison { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));", css)
        self.assertIn(".ww-copy .ww-finding .ww-filter-comparison, .ww-registration-screens { grid-template-columns: 1fr; }", css)
        self.assertEqual(figure.find_previous("h3")["id"], "finding-program-discovery")
        self.assertEqual([x.get_text() for x in figure.select(".ww-filter-view > figcaption")],
                         ["Original", "Proposed interaction"])
        metadata = json.loads((ROOT.parent / "content/sources/womens-wilderness-filter-animation.json").read_text())
        self.assertEqual(metadata["source"]["sha256"],
                         "d114ef437e0ff8a22e1d8ccb1dfd033ce735f654f5ecd4cb8e5730fd56c9796c")
        self.assertEqual(metadata["original"]["crop_source_xyxy_half_open"], [2, 240, 3022, 1800])
        self.assertEqual(metadata["browser_frame"]["address"], "https://womenswilderness.org/programs/")
        self.assertEqual(metadata["browser_frame"]["applies_to"], ["Original screenshot", "Proposed interaction"])
        self.assertTrue(all(metadata["proposed"]["verification"].values()))
        self.assertEqual(metadata["proposed"]["frames"], 270)
        self.assertEqual(metadata["proposed"]["duration_seconds"], 9)
        verification = metadata["proposed"]["verification"]
        for key in (
            "adult_selection_highlight_visible_from_first_frame",
            "adult_close_affordance_inside_highlight",
            "original_adult_text_unchanged",
            "font_family_and_settings_match_original",
            "matching_filter_label_typeface_and_highlight",
            "hiking_close_affordance_inside_highlight",
            "remove_filter_text_removed_from_proposed",
            "original_screenshot_unmodified",
            "remove_filter_region_white_at_proposed_start_and_end",
            "close_x_rendered_inside_hiking_highlight",
            "no_plus_between_filter_labels",
        ):
            self.assertTrue(verification[key])
        typography = metadata["proposed"]["chip_typography"]
        self.assertEqual((typography["text"], typography["font_family"], typography["weight"],
                          typography["size_css_px"], typography["line_height_css_px"]),
                         ("Hiking", "Windsor Roman", 500, 24, 24))
        self.assertEqual((typography["style"], typography["letter_spacing"],
                          typography["text_transform"]), ("normal", "normal", "none"))
        self.assertEqual(typography["source_ink_rgb"], [120, 21, 98])
        self.assertEqual(
            typography["selection_highlight"],
            "No fill; matching #FFDA00 outline, 3px stroke, and 10px radius for Adult and Hiking",
        )
        font_source = metadata["font_source"]
        self.assertEqual(font_source["font_resource_url"],
                         "https://womenswilderness.org/wp-content/uploads/2025/10/Windsor-BT-Roman.ttf")
        self.assertEqual(font_source["family"], "Windsor Roman")
        self.assertEqual(font_source["computed_css"], {
            "weight": "500",
            "font_size": "24px",
            "line_height": "24px",
            "font_style": "normal",
            "letter_spacing": "normal",
            "text_transform": "none",
        })
        self.assertEqual(font_source["adult_reference_ink_bbox_xyxy"], [1045, 677, 1175, 712])
        self.assertEqual(font_source["browser_canvas_adult_metrics"], {
            "advance_width_px": 128,
            "actual_bounding_box_left_px": 0,
            "actual_bounding_box_right_px": 130,
            "actual_bounding_box_ascent_px": 35,
            "actual_bounding_box_descent_px": 0,
        })
        label = ROOT.parent / font_source["hiking_label_raster"]["file"]
        self.assertEqual(hashlib.sha256(label.read_bytes()).hexdigest(),
                         font_source["hiking_label_raster"]["sha256"])
        self.assertEqual(font_source["hiking_label_raster"]["dimensions_px"], [154, 43])
        self.assertTrue(font_source["hiking_label_raster"]["font_file_not_redistributed"])
        urls = {}
        for name, entry in metadata["outputs"].items():
            asset = ROOT.parent / name
            self.assertEqual(hashlib.sha256(asset.read_bytes()).hexdigest(), entry["sha256"])
            urls[asset.name] = "/assets/" + asset.name + "?v=" + entry["sha256"][:12]
        image = figure.select_one(".ww-filter-original-image")
        self.assertEqual(image["src"], urls["ww-filter-original.png"])
        self.assertEqual(image.parent["href"], image["src"])
        self.assertEqual(image.parent.parent["class"], ["ww-browser-frame"])
        self.assertEqual((image["width"], image["height"]), ("3020", "1560"))
        self.assertIn(b"iCCP", (ROOT / "assets/ww-filter-original.png").read_bytes())
        self.assertIn(b"ICC_PROFILE\x00", (ROOT / "assets/ww-filter-hiking-poster.jpg").read_bytes())
        video = figure.video
        self.assertEqual(video.parent["class"], ["ww-browser-frame"])
        self.assertEqual(len(figure.select(".ww-browser-url-text")), 2)
        self.assertEqual(
            [x.get_text(strip=True) for x in figure.select(".ww-browser-url-text")],
            ["womenswilderness.org/programs/"] * 2,
        )
        self.assertIn("highlighted from the first frame", metadata["proposed"]["new_ui_only"][1])
        self.assertIn("Adult has its own ×", metadata["proposed"]["new_ui_only"][2])
        self.assertIn("identical CSS font settings", metadata["proposed"]["new_ui_only"][3])
        self.assertIn("removed throughout the Proposed view", metadata["proposed"]["new_ui_only"][4])
        self.assertEqual(metadata["proposed"]["source_geometry_xyxy_half_open"]["all_adult_sidebar_outline"],
                         [329, 1439, 775, 1482])
        self.assertEqual(metadata["proposed"]["source_geometry_xyxy_half_open"]["adult_filter_label_outline"],
                         [1038, 663, 1208, 722])
        self.assertEqual(metadata["proposed"]["source_geometry_xyxy_half_open"]["adult_close_x"],
                         [1186, 686, 1202, 702])
        self.assertEqual(metadata["proposed"]["source_geometry_xyxy_half_open"]["hiking_chip"],
                         [1220, 664, 1414, 722])
        self.assertEqual(metadata["proposed"]["source_geometry_xyxy_half_open"]["hiking_text_origin"],
                         [1227, 677])
        self.assertEqual(metadata["proposed"]["source_geometry_xyxy_half_open"]["hiking_close_x"],
                         [1392, 686, 1408, 702])
        for attribute in ("autoplay", "muted", "loop", "playsinline"):
            self.assertTrue(video.has_attr(attribute))
        self.assertFalse(video.has_attr("controls"))
        self.assertEqual((video["width"], video["height"]), ("1510", "780"))
        self.assertEqual(video["poster"], urls["ww-filter-hiking-poster.jpg"])
        self.assertEqual([x["type"] for x in video.select("source")], ["video/webm", "video/mp4"])
        for source in video.select("source"):
            self.assertEqual(source["src"], urls["ww-filter-hiking." + source["type"].split("/")[1]])
        self.assertIsNone(figure.find("figcaption", recursive=False))
        self.assertNotIn("aria-describedby", video.attrs)
        self.assertIn("Adult is preselected", video["aria-label"])

    def test_womens_wilderness_separates_findings_from_recommendations(self):
        soup = BeautifulSoup((ROOT / "project/womens-wilderness/index.html").read_text(), "html.parser")
        findings = soup.select(".ww-finding")
        expected_observations = ["A few participants were unsure", "Some participants wanted to combine", "Some participants encountered events"]
        expected_recommendations = ["Use consistent terminology", "Allow visitors to combine", "Clearly display registration status"]
        self.assertEqual(len(findings), 3)
        for finding, observation_text, recommendation_text in zip(findings, expected_observations, expected_recommendations):
            observation = finding.select_one(":scope > .ww-finding-observation")
            callout = finding.select_one(":scope > .ww-recommendation")
            self.assertEqual(observation.strong.get_text(strip=True), "What we learned:")
            self.assertIn(observation_text, observation.get_text(" ", strip=True))
            self.assertEqual(callout.strong.get_text(strip=True), "Recommendation:")
            self.assertIn(recommendation_text, callout.get_text(" ", strip=True))
            self.assertIs(observation.find_next_sibling(), callout)
            self.assertIn("ww-insight-sources", callout.find_next_sibling().get("class", []))
        self.assertEqual(len(findings[2].select(".ww-recommendation p")), 2)
        self.assertIn("cancellation waitlist", findings[2].select_one(".ww-recommendation").get_text())
        css = (ROOT / "assets/womens-wilderness.css").read_text()
        self.assertIn("border-left: 3px solid #4830e6", css)
        self.assertIn(".ww-finding .ww-recommendation", css)
        self.assertIn("background: #f5f3ff", css)

    def test_womens_wilderness_recommendation_sources(self):
        soup = BeautifulSoup((ROOT / "project/womens-wilderness/index.html").read_text(), "html.parser")
        expected = [
            [("Competitive Analysis", "ww-source--competitive"), ("Usability Interview", "ww-source--interview")],
            [("Usability Interview", "ww-source--interview")],
            [("Competitive Analysis", "ww-source--competitive"), ("Usability Interview", "ww-source--interview")],
        ]
        findings = soup.select(".ww-finding")
        self.assertEqual(len(findings), 3)
        for finding, sources in zip(findings, expected):
            wrapper = finding.select_one(".ww-insight-sources")
            self.assertEqual(wrapper.span.get_text(strip=True), "Source:")
            self.assertEqual(wrapper.ul["aria-label"], "Research sources")
            self.assertEqual([(li.get_text(strip=True), li["class"][0]) for li in wrapper.select("li")], sources)
            self.assertIs(wrapper.find_next_sibling(), finding.select_one(".ww-evidence"))
        css = (ROOT / "assets/womens-wilderness.css").read_text()
        self.assertIn("background: #ffe1bf; color: #8a3c05", css)
        self.assertIn("background: #e8dcff; color: #5826a0", css)
        page = soup.get_text(" ", strip=True)
        for removed in ("Proposed terminology: use “Courses”", "Multi-select “Adult” and “Hiking”", "Original program cards compared with the proposed", "View full-size animation (WebM)"):
            self.assertNotIn(removed, page)

    def test_womens_wilderness_comparison_intro(self):
        soup = BeautifulSoup((ROOT / "project/womens-wilderness/index.html").read_text(), "html.parser")
        self.assertIsNone(soup.select_one("#desk-research, #competitive-analysis, .ww-desk-recording"))
        comparison = soup.select_one(".ww-comparison")
        self.assertEqual(
            comparison.find_previous_sibling("p").get_text(),
            "We compared Women’s Wilderness to Backcountry Beauties. I was responsible for searching for a specific program and event, and this is what I uncovered:",
        )

    def test_womens_wilderness_comparison_screenshots(self):
        soup = BeautifulSoup((ROOT / "project/womens-wilderness/index.html").read_text(), "html.parser")
        points = soup.select(".ww-comparison > li")
        self.assertEqual([point.h3.get_text() for point in points], ["Program categories", "Program card details", "Closed events"])
        self.assertFalse(soup.select(".ww-comparison-number"))
        self.assertEqual([p.get_text() for p in soup.select(".ww-comparison > li p")], ["First-time users may need time to understand the differences between them.", "All the activities are listed under Trips.", "Activity overview cards highlight essential program details for each activity.", "Users need to visit each event page to find the event details.", "Users need to visit the activity’s program page to find out if registration has closed.", "Users have the option to join the waitlist for these events."])
        for point in points:
            self.assertFalse(point.select("video"))
            self.assertEqual(len(point.select("img")), 2)
            for image in point.select("img"):
                self.assertTrue(image["alt"])
                self.assertEqual(image.find_parent("a")["href"], image["src"])
                asset = ROOT / urlsplit(image["src"]).path.lstrip("/")
                self.assertIn("?v=" + hashlib.sha256(asset.read_bytes()).hexdigest()[:12], image["src"])

        self.assertEqual(len(soup.select(".ww-shot-wrap")), 4)
        self.assertEqual(len(soup.select(".ww-comparison .ww-callout")), 6)
        self.assertFalse(soup.select(".ww-key-insights"))
        self.assertIsNotNone(soup.select_one(".ww-benchmark-copy .ww-benchmark-summary"))
        self.assertIsNotNone(soup.select_one(".ww-benchmark-results table"))
        self.assertEqual(soup.select_one(".ww-benchmark-summary").get_text(), "Overall: Both platforms provide a clear way to navigate the outdoor programs from the homepage, with Backcountry Beauties excelling in task speed and Women’s Wilderness leading in ease of use.")
        self.assertIn("border: 2px solid #aa8200; pointer-events: none", (ROOT / "assets/womens-wilderness.css").read_text())
        self.assertIn('color: #08082c; font: 400 16px/1.6 "PT Sans"', (ROOT / "assets/womens-wilderness.css").read_text())
        rows = soup.select(".ww-benchmark tbody tr")
        self.assertEqual([r.th.get_text(strip=True) for r in rows], ["Time on task", "Task success", "Ease of use"])
        self.assertEqual([[cell.get_text(strip=True) for cell in row.select("td")] for row in rows], [["B", "A"], ["B", "B"], ["A", "B"]])
        self.assertIn("C: 46–70% Okay", soup.select_one(".ww-benchmark-legend").get_text())
        css = (ROOT / "assets/womens-wilderness.css").read_text()
        self.assertIn(".ww-grade-b { background: #c7f3e8; color: #075c4b; }", css)
        self.assertIn("column-gap: 40px; row-gap: 30px;", css)
        self.assertIn("border-left: 3px solid #4830e6", css)

    def test_womens_wilderness_reference_phone_frame(self):
        metadata = json.loads((ROOT.parent / "content/sources/womens-wilderness-video-frames.json").read_text())
        phone = metadata["phone_overlay"]
        frame = ROOT.parent / phone["asset"]
        content = frame.read_bytes()
        self.assertEqual(hashlib.sha256(content).hexdigest(), phone["overlay_sha256"])
        self.assertEqual(content[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(
            (int.from_bytes(content[16:20], "big"), int.from_bytes(content[20:24], "big")),
            (440, 903),
        )
        self.assertEqual(content[25], 6)  # RGBA, including the transparent live screen.
        reference = ROOT.parent / phone["reference"]
        self.assertEqual(hashlib.sha256(reference.read_bytes()).hexdigest(), phone["reference_sha256"])
        self.assertEqual(phone["clock"]["text"], "12:37")
        self.assertIn("not recording-time evidence", phone["normalization"])
        css = ROOT / "assets/womens-wilderness.css"
        self.assertIn("/assets/ww-iphone-frame.png?v=" + phone["overlay_sha256"][:12], css.read_text())
        soup = BeautifulSoup((ROOT / "project/womens-wilderness/index.html").read_text(), "html.parser")
        self.assertIn(
            "?v=" + hashlib.sha256(css.read_bytes()).hexdigest()[:12],
            soup.select_one('link[href^="/assets/womens-wilderness.css"]')["href"],
        )

    def test_script_integrity_still_matches(self):
        for page in ROOT.rglob("*.html"):
            soup = BeautifulSoup(page.read_text(), "html.parser")
            for script in soup.select("script[src][integrity]"):
                content = (ROOT / urlsplit(script["src"]).path.lstrip("/")).read_bytes()
                algorithm = script["integrity"].split("-", 1)[0]
                expected = algorithm + "-" + base64.b64encode(hashlib.new(algorithm, content).digest()).decode()
                self.assertEqual(script["integrity"], expected)

    def test_original_interaction_runtime_is_untouched(self):
        # The known-working runtime from the owner's selected commit 320f0ca.
        content = (ROOT / "assets/29133ca8abc58af805e3.js").read_bytes()
        self.assertEqual(
            hashlib.sha256(content).hexdigest(),
            "75b351485c3eaf585a3ad997c032aad52d0775f8189c9638a0ad93401933bec8",
        )
