# CraftReply Chat Widget Guide

This self-contained chat widget allows you to embed the CraftReply AI assistant into any website.

## Files
- `widget.js`: The main script that handles rendering and logic.
- `test_widget.html`: A demo page showing the widget embedded into a site matching the Crafting Bot Studio brand.

## How to Embed
Add the following code before the closing `</body>` tag of your website:

```html
<!-- CraftReply Widget Configuration -->
<script>
    window.CraftReplyConfig = {
        shopId: 'your-shop-id',
        apiUrl: 'https://your-api-endpoint.com/chat',
        mock: false, // Set to true for offline demo mode
        primaryColor: '#7c3aed',
        accentColor: '#db2777',
        title: 'Crafting Bot Studio AI',
        welcomeMessage: 'Welcome to Crafting Bot Studio! 🎨 I am your AI assistant.'
    };
</script>
<script src="https://path-to-your-cdn.com/widget.js"></script>
```

## Features
- **Shadow DOM Isolation**: Styles won't leak out and affect the host site.
- **Mobile Responsive**: Adapts layout for mobile devices.
- **Mock Mode**: Useful for demonstrations when the backend is not connected.
- **Persistence**: Remembers the conversation history during the browser session using `sessionStorage`.
- **Customizable**: Colors, titles, and welcome messages can be configured via `window.CraftReplyConfig`.
- **Stripe Integration**: Supports displaying "Complete Order" buttons when the API returns a payment link.

## Brand Matching
The widget is pre-configured to match the **Crafting Bot Studio** brand:
- **Font**: Uses 'Pacifico' for headers.
- **Colors**: Uses a warm gradient of purple and pink.
- **Tone**: Friendly and helpful for crafters.
