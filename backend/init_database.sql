CREATE DATABASE yolo_detection;

USE yolo_detection;

DROP TABLE IF EXISTS events;
DROP TABLE IF EXISTS camera;

CREATE TABLE `camera` (
    `id` INT(11) NOT NULL AUTO_INCREMENT,
    `camera_id` INT(11) NOT NULL DEFAULT 1,
    `rtsp_url` VARCHAR(512) NOT NULL,
    `location` VARCHAR(255),
    `status` VARCHAR(20) DEFAULT 'stopped',
    `source_type` VARCHAR(20) DEFAULT 'file' COMMENT '视频源类型: rtsp 或 file',
    PRIMARY KEY (`id`)
);

CREATE TABLE `events` (
    `id` INT(11) NOT NULL AUTO_INCREMENT,
    `camera_id` INT(11) NOT NULL DEFAULT 1,
    `anomaly_type` VARCHAR(50) NOT NULL,
    `confidence` FLOAT,
    `screenshot_path` VARCHAR(512),
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (`id`),
    KEY `idx_created_at` (`created_at`)
);

INSERT INTO `camera` (`camera_id`, `rtsp_url`, `location`, `status`, `source_type`) 
VALUES (1, 'd:/Desktop/GraduationProjectCode/backend/videos/video01.mp4', '默认摄像头', 'stopped', 'file');
