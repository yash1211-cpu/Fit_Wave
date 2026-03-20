-- Create database
CREATE DATABASE IF NOT EXISTS fitwave_db;
USE fitwave_db;

-- Users table
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('user','admin') DEFAULT 'user',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Programs table
CREATE TABLE programs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    category VARCHAR(50),
    duration VARCHAR(50),
    image_url VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Trainers table
CREATE TABLE trainers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    specialty VARCHAR(100),
    bio TEXT,
    image_url VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Pricing plans table
CREATE TABLE pricing (
    id INT AUTO_INCREMENT PRIMARY KEY,
    plan_name VARCHAR(100) NOT NULL,
    price DECIMAL(10,2),
    features TEXT,  -- store as comma separated or JSON
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Blog posts table
CREATE TABLE blog (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    content TEXT,
    author VARCHAR(100),
    image_url VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Contact messages table
CREATE TABLE contacts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL,
    message TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Joined programs (many-to-many users <-> programs)
CREATE TABLE joined_programs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    program_id INT NOT NULL,
    joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (program_id) REFERENCES programs(id) ON DELETE CASCADE
);

-- Newsletter subscriptions
CREATE TABLE newsletter (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(100) UNIQUE NOT NULL,
    subscribed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert sample data
-- Password for admin: admin123 (hashed with werkzeug)
INSERT INTO users (username, email, password_hash, role) VALUES
('admin', 'admin@fitwave.com', 'scrypt:32768:8:1$Lr2P2FOWF8GFwV68$d1f9f8c0e0b8f4a7e9b9a5c6d4e3f2a1b0c9d8e7f6a5b4c3d2e1f0a9b8c7d6e5', 'admin'),
('Yash Pandya', 'yash@example.com', 'scrypt:32768:8:1$Lr2P2FOWF8GFwV68$d1f9f8c0e0b8f4a7e9b9a5c6d4e3f2a1b0c9d8e7f6a5b4c3d2e1f0a9b8c7d6e5', 'user');

INSERT INTO programs (name, description, category, duration, image_url) VALUES
('Weight Loss Bootcamp', 'Intensive 4-week program to shed pounds.', 'weight loss', '4 weeks', 'https://media.istockphoto.com/id/1358495514/photo/man-silhouette-walking-in-dark-corridor-athlete-taking-break-after-workout.jpg?s=612x612&w=0&k=20&c=EPTuxjOvI_c-anU8ED7s4yhSkTpbhUo1gqbLjXLQeuI='),
('Muscle Building', 'Gain lean muscle with progressive overload.', 'muscle building', '8 weeks', 'https://media.istockphoto.com/id/1358108974/photo/athlete-standing-in-modern-gym-muscular-woman-holding-skipping-rope-in-hands.jpg?s=612x612&w=0&k=20&c=DG9WcS38GPWfZCycbcUUnfF0obdbo2NnOtRNR6_tnfU='),
('Yoga Flow', 'Improve flexibility and reduce stress.', 'yoga', 'Ongoing', 'https://media.istockphoto.com/id/928849430/photo/young-woman-meditating-by-peaceful-sea.jpg?s=612x612&w=0&k=20&c=tuQuFmiCy_tVx9JQ714H1deF1ONigoTpnFqqq0fpWJE=');

INSERT INTO trainers (name, specialty, bio, image_url) VALUES
('Yash Pandya', 'Strength & Conditioning', 'Certified personal trainer with 10 years experience.', 'https://media.istockphoto.com/id/942145636/photo/young-fitness-instructor-reading-a-training-plan-in-a-gym.jpg?s=612x612&w=0&k=20&c=xMyazDcB3cg5ZltR8EnuwBtRiUg4JOdQRg-QQMrTYik='),
('Dharmesh Kumar', 'Yoga & Mindfulness', 'Yoga instructor specializing in vinyasa flow.', 'https://media.istockphoto.com/id/1040501222/photo/portrait-of-a-personal-trainer-in-the-gym.jpg?s=612x612&w=0&k=20&c=Xdmp8LM2OCBkwtbWELRkYoQlsT9OZECtq--7gE5BPLg='),
('Dhaval Kumar', 'Weight Loss Specialist', 'Helped 500+ clients achieve their goals.', 'https://media.istockphoto.com/id/1152601146/photo/confident-young-macho-man-with-arms-crossed.jpg?s=612x612&w=0&k=20&c=y31UFFRjL84CI6IKcA8tomqgMIXY3PuvKbqN2p1r9fE=');

INSERT INTO pricing (plan_name, price, features) VALUES
('Basic', 29.99, 'Access to gym, 2 group classes per week'),
('Premium', 49.99, 'Unlimited classes, locker, 1 PT session/month'),
('Elite', 79.99, 'All Premium features + nutrition coaching');

INSERT INTO blog (title, content, author, image_url) VALUES
('5 Tips for Effective Workouts', 'Lorem ipsum dolor sit amet...', 'Admin', 'https://media.istockphoto.com/id/530588768/photo/muscular-man.jpg?s=612x612&w=0&k=20&c=NNzoS3B3yn71njNSY2yjcHiFWvEk_nVWhtHlyrt6z1E='),
('The Benefits of Cardio', 'Consectetur adipiscing elit...', 'Admin', 'https://media.istockphoto.com/id/1382159894/photo/medical-care-healthcare-donation-doctor-hand-heart.jpg?s=612x612&w=0&k=20&c=vqsOqnxjETCUNIdOEjfIdoeJz_IDpnAAGUWSBfWWjLU=');

INSERT INTO newsletter (email) VALUES ('test@example.com');

-- Products table (supplements & equipment)
CREATE TABLE products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    price DECIMAL(10,2) NOT NULL,
    category ENUM('supplement','equipment') NOT NULL,
    image_url VARCHAR(255),
    stock INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Orders table
CREATE TABLE orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    total_amount DECIMAL(10,2) NOT NULL,
    status ENUM('pending','paid','shipped','delivered','cancelled') DEFAULT 'pending',
    payment_method VARCHAR(50),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Order items (can hold both products and memberships)
CREATE TABLE order_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    product_id INT NULL,                     -- NULL for membership purchases
    membership_plan_name VARCHAR(100) NULL,  -- filled only for memberships
    membership_price DECIMAL(10,2) NULL,     -- price at purchase time
    quantity INT NOT NULL DEFAULT 1,
    price DECIMAL(10,2) NOT NULL,            -- line total (quantity * unit price)
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE SET NULL
);

-- Sample products
INSERT INTO products (name, description, price, category, image_url, stock) VALUES
('Whey Protein Powder', 'Premium whey protein for muscle recovery.', 49.99, 'supplement', 'https://images.pexels.com/photos/5236668/pexels-photo-5236668.jpeg', 50),
('Creatine Monohydrate', 'Increase strength and power.', 29.99, 'supplement', 'https://placehold.co/400x400/1a1a1a/ff4444?text=Creatine', 30),
('Yoga Mat', 'Non-slip mat for yoga and workouts.', 19.99, 'equipment', 'https://placehold.co/400x400/1a1a1a/ff4444?text=Yoga+Mat', 100),
('Adjustable Dumbbells', 'Space-saving weight set.', 199.99, 'equipment', 'https://placehold.co/400x400/1a1a1a/ff4444?text=Dumbbells', 10);