const express = require('express');
const { connectDB } = require('./db');
const { authenticateToken } = require('./auth');

const app = express();
app.use(express.json());

// Connect database
connectDB();

// Open route
app.get('/api/health', (req, res) => {
  res.json({ status: 'healthy', uptime: process.uptime() });
});

// Protected route using authentication middleware
app.get('/api/user/profile', authenticateToken, (req, res) => {
  res.json({ message: 'Success! Accessible only with valid JWT.', user: req.user });
});

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});
