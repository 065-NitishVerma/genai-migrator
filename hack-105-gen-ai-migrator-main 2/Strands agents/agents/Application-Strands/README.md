# AI Migration Assistant Web Application

A comprehensive web application that helps you migrate applications to AWS using AI-powered assistance through Amazon Bedrock agents.

## Features

- **File Upload**: Upload assessment-output.json files to S3
- **AI-Powered Resource Creation**: Automatically create AWS resources for each application using Bedrock agents
- **Progress Tracking**: Real-time progress monitoring with deployment simulation
- **CMF Integration**: Generate CMF intake forms automatically
- **Download Management**: Secure download links for generated forms
- **AI Chat Interface**: Interactive chat with Bedrock agents for migration assistance

## Prerequisites

1. **AWS CLI configured** with appropriate credentials
2. **Node.js** (version 14 or higher)
3. **AWS Permissions** for:
   - S3 bucket access (`aim-applications-config-bucket`)
   - Bedrock agent access (Agent ID: `WERAFU0BQF`, Alias ID: `ZB6K8DVWLD`)

## Setup Instructions

### 1. Install Dependencies

```bash
cd "/Users/nitverse/Desktop/AI Migrator/Application"
npm install
```

### 2. Configure Environment

The `.env` file is already configured with:
- S3 bucket: `aim-applications-config-bucket`
- Bedrock Agent ID: `WERAFU0BQF`
- Bedrock Agent Alias ID: `ZB6K8DVWLD`
- AWS Region: `us-east-1`

### 3. Verify AWS Configuration

Make sure your AWS CLI is configured:

```bash
aws configure list
aws s3 ls s3://aim-applications-config-bucket
```

### 4. Start the Application

```bash
npm start
```

Or for development with auto-reload:

```bash
npm run dev
```

The application will be available at: `http://localhost:3000`

## Usage Workflow

### 1. Upload Assessment File
- Click "Choose File" and select your `assessment-output.json`
- Click "Process File" to upload to S3

### 2. Review Applications
- The app will display all detected applications from your JSON file
- Applications detected: ECommerce-Frontend, ECommerce-Backend, Linux-App

### 3. Create Resources
- Click "Create Resources" to start the AI-powered resource creation
- The system will make separate Bedrock queries for each application
- Progress bar shows deployment status (simulates 5-minute deployment time)

### 4. Generate CMF Form
- After resources are created, click "Create CMF Intake Form"
- The Bedrock agent will generate and upload the form to S3

### 5. Download and Setup
- Download the generated CMF intake form
- Follow the provided setup instructions for CMF configuration

### 6. AI Chat Support
- Use the chat interface to ask questions about your migration
- The AI assistant uses the same Bedrock agent for consistent responses

## API Endpoints

- `POST /api/upload` - Upload assessment file
- `POST /api/bedrock/query` - Query Bedrock agent
- `POST /api/create-resources` - Create resources for all applications
- `POST /api/create-cmf-form` - Generate CMF intake form
- `GET /api/download-cmf-form` - Get download link for CMF form
- `GET /api/session/:sessionId` - Get session information

## File Structure

```
Application/
├── server.js              # Express server with AWS integrations
├── package.json           # Dependencies and scripts
├── .env                   # Environment configuration
├── README.md             # This file
└── public/
    ├── index.html        # Main HTML interface
    ├── styles.css        # CSS styling
    └── script.js         # Frontend JavaScript logic
```

## Security Notes

- AWS credentials are loaded from your local AWS CLI configuration
- S3 download links are pre-signed with 1-hour expiration
- Session data is stored in memory (consider Redis for production)

## Troubleshooting

### Common Issues

1. **AWS Credentials Error**
   ```bash
   aws configure
   # Enter your AWS Access Key ID, Secret Access Key, and region
   ```

2. **S3 Bucket Access Denied**
   - Verify bucket exists: `aws s3 ls s3://aim-applications-config-bucket`
   - Check IAM permissions for S3 access

3. **Bedrock Agent Access Denied**
   - Verify agent exists and you have permissions
   - Check the agent ID and alias ID in `.env`

4. **Port Already in Use**
   ```bash
   # Change PORT in .env file or kill existing process
   lsof -ti:3000 | xargs kill -9
   ```

### Debug Mode

Set environment variable for detailed logging:
```bash
DEBUG=* npm start
```

## Production Deployment

For production deployment, consider:

1. **Session Storage**: Replace in-memory sessions with Redis or database
2. **Authentication**: Add user authentication and authorization
3. **HTTPS**: Enable SSL/TLS encryption
4. **Environment Variables**: Use AWS Systems Manager Parameter Store
5. **Monitoring**: Add CloudWatch logging and monitoring
6. **Load Balancing**: Use Application Load Balancer for high availability

## Support

For issues or questions about this application, please check:
1. AWS Bedrock agent configuration
2. S3 bucket permissions
3. Network connectivity to AWS services
